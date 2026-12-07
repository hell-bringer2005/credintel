"""
CardAdvisor CSV Data Loader Service
Ingests the CardAdvisor India Credit Cards dataset (cardadvisor-india-credit-cards.csv)
and maps it to the existing SQLAlchemy schema. Handles 282 cards across 20+ issuers.

Mapping:
- cardKey → slug
- name → card name
- issuer → bank (auto-creates new banks)
- network → card_networks (auto-creates)
- tier → card tier (MID → MID_TIER mapping)
- annualFeeRs, joiningFeeRs, feeWaiverSpendRs, forexMarkupPct, aprMonthlyPct → CardVersion
- rewardRateMinPct/rewardRateMaxPct → synthetic RewardRule (GENERAL base + accelerated)
"""

import csv
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.bank import Bank, CardNetwork
from app.models.card import Card, CardVersion
from app.models.reward import RewardProgram, RewardRule, RewardExclusion
from app.models.source import Source


# Issuer name → (bank_code, bank_name) mapping for new issuers not in seed data
ISSUER_MAP: Dict[str, tuple] = {
    "AMEX": ("AMEX", "American Express India"),
    "AXIS": ("AXIS", "Axis Bank"),
    "HDFC": ("HDFC", "HDFC Bank"),
    "ICICI": ("ICICI", "ICICI Bank"),
    "SBI": ("SBI", "SBI Card"),
    "IDFC": ("IDFC", "IDFC FIRST Bank"),
    "INDUSIND": ("INDUSIND", "IndusInd Bank"),
    "KOTAK": ("KOTAK", "Kotak Mahindra Bank"),
    "AU": ("AU", "AU Small Finance Bank"),
    "BOB": ("BOB", "Bank of Baroda"),
    "RBL": ("RBL", "RBL Bank"),
    "YES": ("YES", "YES Bank"),
    "HSBC": ("HSBC", "HSBC Bank India"),
    "SC": ("SC", "Standard Chartered Bank"),
    "FEDERAL": ("FEDERAL", "Federal Bank"),
    "CUB": ("CUB", "City Union Bank"),
    "CSB": ("CSB", "CSB Bank"),
    "SBM": ("SBM", "SBM Bank India"),
    "SLICE": ("SLICE", "slice"),
    "UNITY": ("UNITY", "Unity Small Finance Bank"),
    "UTKARSH": ("UTKARSH", "Utkarsh Small Finance Bank"),
}

# Network name → code
NETWORK_MAP: Dict[str, str] = {
    "VISA": "VISA",
    "MASTERCARD": "MASTERCARD",
    "RUPAY": "RUPAY",
    "AMEX": "AMEX",
    "DINERS": "DINERS",
}

# Tier normalization
TIER_MAP: Dict[str, str] = {
    "ENTRY": "ENTRY",
    "MID": "MID_TIER",
    "PREMIUM": "PREMIUM",
    "SUPER_PREMIUM": "ULTRA_PREMIUM",
}


class CardAdvisorLoader:
    def __init__(self, csv_path: str = None):
        if csv_path is None:
            # Try multiple locations
            candidates = [
                Path(__file__).resolve().parents[4] / ".hermes" / "desktop-attachments" / "cardadvisor-india-credit-cards.csv",
                Path(__file__).resolve().parents[4] / "data" / "reference" / "cardadvisor-india-credit-cards.csv",
                Path("data/reference/cardadvisor-india-credit-cards.csv"),
                Path(".hermes/desktop-attachments/cardadvisor-india-credit-cards.csv"),
            ]
            for p in candidates:
                if p.exists():
                    csv_path = str(p)
                    break
            if csv_path is None:
                csv_path = str(candidates[0])  # fallback, will raise FileNotFoundError
        self.csv_path = csv_path

    def load_csv(self) -> List[Dict[str, Any]]:
        """Load and parse the CSV file, skipping comment lines."""
        records = []
        with open(self.csv_path, mode="r", encoding="utf-8") as f:
            # Filter out comment lines starting with #
            lines = [line for line in f if not line.strip().startswith("#")]
            reader = csv.DictReader(lines)
            for row in reader:
                records.append(row)
        return records

    def _safe_float(self, val: Optional[str]) -> float:
        """Safely convert string to float, defaulting to 0.0."""
        if not val or val.strip() == "":
            return 0.0
        try:
            return float(val.strip())
        except (ValueError, TypeError):
            return 0.0

    def _safe_int(self, val: Optional[str]) -> Optional[int]:
        """Safely convert string to int, defaulting to None."""
        if not val or val.strip() == "":
            return None
        try:
            return int(float(val.strip()))
        except (ValueError, TypeError):
            return None

    def _normalize_tier(self, tier: str) -> str:
        """Normalize tier names (MID → MID_TIER, SUPER_PREMIUM → ULTRA_PREMIUM)."""
        tier = tier.strip().upper() if tier else "ENTRY"
        return TIER_MAP.get(tier, "ENTRY")

    def ingest_csv(self, session: Session) -> Dict[str, int]:
        """
        Ingest CSV data into the database.
        Returns counts of created entities.
        """
        records = self.load_csv()
        counts = {
            "banks_created": 0,
            "networks_created": 0,
            "cards_created": 0,
            "versions_created": 0,
            "rules_created": 0,
            "sources_created": 0,
            "total_records": len(records),
        }

        # Cache for banks and networks to avoid repeated lookups
        bank_cache: Dict[str, Bank] = {}
        network_cache: Dict[str, CardNetwork] = {}

        for row in records:
            card_key = row.get("cardKey", "").strip()
            if not card_key:
                continue

            issuer = row.get("issuer", "").strip()
            network_name = row.get("network", "VISA").strip().upper()

            # Get or create bank
            if issuer not in bank_cache:
                bank_code, bank_name = ISSUER_MAP.get(issuer, (issuer[:10], issuer))
                bank = session.query(Bank).filter_by(code=bank_code).first()
                if not bank:
                    bank = Bank(
                        name=bank_name,
                        code=bank_code,
                        logo_url=None,
                        website_url=None,
                    )
                    session.add(bank)
                    session.flush()
                    counts["banks_created"] += 1
                bank_cache[issuer] = bank
            bank_obj = bank_cache[issuer]

            # Get or create network
            network_code = NETWORK_MAP.get(network_name, "VISA")
            if network_code not in network_cache:
                network = session.query(CardNetwork).filter_by(code=network_code).first()
                if not network:
                    network = CardNetwork(
                        name=network_name.title() if network_name != "RUPAY" else "RuPay",
                        code=network_code,
                    )
                    session.add(network)
                    session.flush()
                    counts["networks_created"] += 1
                network_cache[network_code] = network
            net_obj = network_cache[network_code]

            # Check if card already exists (by slug)
            card_obj = session.query(Card).filter_by(slug=card_key).first()
            if not card_obj:
                tier = self._normalize_tier(row.get("tier", ""))
                card_obj = Card(
                    bank_id=bank_obj.id,
                    network_id=net_obj.id,
                    name=row.get("name", card_key).strip(),
                    slug=card_key,
                    tier=tier,
                    target_segment=row.get("name", "").strip(),
                    is_active=True,
                )
                session.add(card_obj)
                session.flush()
                counts["cards_created"] += 1

            # Check if version exists
            version_name = "v2024.1"
            ver_obj = session.query(CardVersion).filter_by(
                card_id=card_obj.id, version_name=version_name
            ).first()
            if ver_obj and ver_obj.reward_program:
                rp = ver_obj.reward_program
                imported = [r for r in rp.rules if r.source and r.source.name.startswith("CardAdvisor Dataset")]
                if imported and len(imported) == len(rp.rules):
                    rp.currency_name = "Estimated INR reward value"
                    rp.point_monetary_value_inr = 1.0
                    rp.expiry_period_months = None
                    ver_obj.forex_markup_percent = self._safe_float(row.get("forexMarkupPct")) if row.get("forexMarkupPct", "").strip() else -1
                    ver_obj.apr_percent = self._safe_float(row.get("aprMonthlyPct")) * 12 if row.get("aprMonthlyPct", "").strip() else -1
                    for rule in imported:
                        rule.source.source_type = "THIRD_PARTY_DATASET"
                        rule.source.verification_status = "UNVERIFIED"
                        rule.source.confidence_score = 0.0
                        if rule.rule_type == "BASE":
                            rule.point_rate_percent = self._safe_float(row.get("rewardRateMinPct"))
                            rule.min_tx_amount = 0.0
                        else:
                            session.delete(rule)
                continue
            if not ver_obj:
                annual_fee = self._safe_float(row.get("annualFeeRs"))
                joining_fee = self._safe_float(row.get("joiningFeeRs"))
                fee_waiver = self._safe_float(row.get("feeWaiverSpendRs")) if row.get("feeWaiverSpendRs") else None
                forex = self._safe_float(row.get("forexMarkupPct"))
                apr = self._safe_float(row.get("aprMonthlyPct"))

                ver_obj = CardVersion(
                    card_id=card_obj.id,
                    version_name=version_name,
                    effective_from=datetime(2024, 1, 1).date(),
                    effective_to=None,
                    is_current=True,
                    joining_fee=joining_fee,
                    annual_fee=annual_fee,
                    renewal_fee=annual_fee,
                    fee_waiver_spend_threshold=fee_waiver if fee_waiver and fee_waiver > 0 else None,
                    forex_markup_percent=forex if row.get("forexMarkupPct", "").strip() else -1,
                    apr_percent=apr * 12 if row.get("aprMonthlyPct", "").strip() else -1,
                )
                session.add(ver_obj)
                session.flush()
                counts["versions_created"] += 1

                # Create source provenance
                source = Source(
                    name=f"CardAdvisor Dataset — {row.get('name', card_key)}",
                    url=row.get("url", f"https://cardadvisor.in/cards/{card_key}"),
                    source_type="THIRD_PARTY_DATASET",
                    verification_status="UNVERIFIED",
                    confidence_score=0.0,
                    effective_date=datetime.strptime(row.get("lastVerified", "2024-01-01"), "%Y-%m-%d").date() if row.get("lastVerified") else datetime(2024, 1, 1).date(),
                )
                session.add(source)
                session.flush()
                counts["sources_created"] += 1

                # Create reward program
                reward_min = self._safe_float(row.get("rewardRateMinPct"))
                reward_max = self._safe_float(row.get("rewardRateMaxPct"))
                if reward_max == 0:
                    reward_max = reward_min

                rp_obj = RewardProgram(
                    card_version_id=ver_obj.id,
                    program_name=f"{row.get('name', card_key)} Rewards",
                    currency_name="Estimated INR reward value",
                    point_monetary_value_inr=1.0,
                    expiry_period_months=None,
                    redemption_fee_inr=0.0,
                )
                session.add(rp_obj)
                session.flush()

                # Create base reward rule
                base_rule = RewardRule(
                    reward_program_id=rp_obj.id,
                    rule_type="BASE",
                    category="GENERAL",
                    multiplier=1.0,
                    point_rate_percent=reward_min,
                    min_tx_amount=0.0,
                    max_tx_amount=None,
                    cap_points=None,
                    cap_period=None,
                    channel="ALL",
                    source_id=source.id,
                )
                session.add(base_rule)
                counts["rules_created"] += 1

                # No category mapping is supplied by the dataset; do not invent accelerated rules.

        session.commit()
        return counts


if __name__ == "__main__":
    import sys
    from app.db.session import SessionLocal

    csv_path = sys.argv[1] if len(sys.argv) > 1 else None
    loader = CardAdvisorLoader(csv_path=csv_path)
    db = SessionLocal()
    try:
        result = loader.ingest_csv(db)
        print("=== CardAdvisor CSV Ingestion Complete ===")
        for k, v in result.items():
            print(f"  {k}: {v}")
    except Exception as e:
        print(f"Error: {e}")
        raise
    finally:
        db.close()
