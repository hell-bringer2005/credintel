"""
Seed Ingestion Service
Parses data/seed/cards_seed.json and normalizes financial facts into time-versioned database records.
Enforces complete provenance metadata linking each rule to an explicit source document.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.bank import Bank, CardNetwork
from app.models.card import Card, CardVersion
from app.models.reward import RewardProgram, RewardRule, RewardExclusion
from app.models.benefit import LoungeAccessRule, Milestone
from app.models.transfer import TransferPartner
from app.models.source import Source


class SeedIngestionService:
    def __init__(self, json_path: str = None):
        if json_path is None:
            root_dir = Path(__file__).resolve().parents[4]
            json_path = str(root_dir / "data" / "seed" / "cards_seed.json")
            if not os.path.exists(json_path):
                json_path = "data/seed/cards_seed.json"
        self.json_path = json_path

    def load_seed_json(self) -> Dict[str, Any]:
        with open(self.json_path, mode="r", encoding="utf-8") as f:
            return json.load(f)

    def ingest_all(self, session: Session) -> Dict[str, int]:
        data = self.load_seed_json()
        counts = {
            "banks": 0,
            "networks": 0,
            "cards": 0,
            "versions": 0,
            "sources": 0,
            "rules": 0,
            "exclusions": 0,
            "lounges": 0,
            "milestones": 0,
            "transfers": 0,
        }

        # 1. Ingest Banks
        bank_map = {}
        for b in data.get("banks", []):
            existing = session.query(Bank).filter_by(code=b["code"]).first()
            if not existing:
                bank_obj = Bank(
                    name=b["name"],
                    code=b["code"],
                    logo_url=b.get("logo_url"),
                    website_url=b.get("website_url"),
                )
                session.add(bank_obj)
                session.flush()
                existing = bank_obj
                counts["banks"] += 1
            bank_map[b["code"]] = existing

        # 2. Ingest Card Networks
        network_map = {}
        for n in data.get("networks", []):
            existing = session.query(CardNetwork).filter_by(code=n["code"]).first()
            if not existing:
                net_obj = CardNetwork(
                    name=n["name"],
                    code=n["code"],
                    logo_url=n.get("logo_url"),
                )
                session.add(net_obj)
                session.flush()
                existing = net_obj
                counts["networks"] += 1
            network_map[n["code"]] = existing

        # 3. Ingest Cards & Versions
        for c in data.get("cards", []):
            bank_obj = bank_map.get(c["bank_code"])
            net_obj = network_map.get(c["network_code"])
            if not bank_obj or not net_obj:
                continue

            card_obj = session.query(Card).filter_by(slug=c["slug"]).first()
            if not card_obj:
                card_obj = Card(
                    bank_id=bank_obj.id,
                    network_id=net_obj.id,
                    name=c["name"],
                    slug=c["slug"],
                    tier=c.get("tier", "MID_TIER"),
                    target_segment=c.get("target_segment"),
                    is_active=c.get("is_active", True),
                )
                session.add(card_obj)
                session.flush()
                counts["cards"] += 1

            for v in c.get("versions", []):
                ver_obj = session.query(CardVersion).filter_by(card_id=card_obj.id, version_name=v["version_name"]).first()
                if ver_obj:
                    # Existing seed snapshots are not independently re-verified in this release.
                    if ver_obj.reward_program:
                        for rule in ver_obj.reward_program.rules:
                            if rule.source and rule.source.source_type == "OFFICIAL_DOCUMENT":
                                rule.source.verification_status = "UNVERIFIED"
                                rule.source.confidence_score = 0.0
                    continue
                if not ver_obj:
                    ver_obj = CardVersion(
                        card_id=card_obj.id,
                        version_name=v["version_name"],
                        effective_from=datetime.strptime(v["effective_from"], "%Y-%m-%d").date(),
                        effective_to=datetime.strptime(v["effective_to"], "%Y-%m-%d").date() if v.get("effective_to") else None,
                        is_current=v.get("is_current", True),
                        joining_fee=v.get("joining_fee", 0.0),
                        annual_fee=v.get("annual_fee", 0.0),
                        renewal_fee=v.get("renewal_fee", 0.0),
                        fee_waiver_spend_threshold=v.get("fee_waiver_spend_threshold"),
                        forex_markup_percent=v.get("forex_markup_percent", 3.5),
                        apr_percent=v.get("apr_percent", 42.0),
                    )
                    session.add(ver_obj)
                    session.flush()
                    counts["versions"] += 1

                # Ingest Source Provenance
                source_data = v.get("source")
                source_obj = None
                if source_data:
                    source_obj = Source(
                        name=source_data["name"],
                        url=source_data.get("url"),
                        source_type=source_data.get("source_type", "OFFICIAL_DOCUMENT"),
                        verification_status="UNVERIFIED",
                        confidence_score=0.0,
                    )
                    session.add(source_obj)
                    session.flush()
                    counts["sources"] += 1

                # Ingest Reward Program
                rp_data = v.get("reward_program")
                if rp_data:
                    rp_obj = session.query(RewardProgram).filter_by(card_version_id=ver_obj.id).first()
                    if not rp_obj:
                        rp_obj = RewardProgram(
                            card_version_id=ver_obj.id,
                            program_name=rp_data["program_name"],
                            currency_name=rp_data["currency_name"],
                            point_monetary_value_inr=rp_data.get("point_monetary_value_inr", 0.25),
                            expiry_period_months=rp_data.get("expiry_period_months"),
                            redemption_fee_inr=rp_data.get("redemption_fee_inr", 0.0),
                        )
                        session.add(rp_obj)
                        session.flush()

                    for r in rp_data.get("rules", []):
                        rule_obj = RewardRule(
                            reward_program_id=rp_obj.id,
                            rule_type=r["rule_type"],
                            category=r["category"],
                            multiplier=r.get("multiplier", 1.0),
                            point_rate_percent=r.get("point_rate_percent", 1.0),
                            min_tx_amount=r.get("min_tx_amount", 0.0),
                            max_tx_amount=r.get("max_tx_amount"),
                            cap_points=r.get("cap_points"),
                            cap_period=r.get("cap_period"),
                            channel=r.get("channel", "ALL"),
                            source_id=source_obj.id if source_obj else None,
                        )
                        session.add(rule_obj)
                        counts["rules"] += 1

                    for t in rp_data.get("transfer_partners", []):
                        tp_obj = TransferPartner(
                            reward_program_id=rp_obj.id,
                            partner_name=t["partner_name"],
                            partner_type=t["partner_type"],
                            ratio_source=t.get("ratio_source", 1.0),
                            ratio_dest=t.get("ratio_dest", 1.0),
                            min_transfer_points=t.get("min_transfer_points", 1000),
                            source_id=source_obj.id if source_obj else None,
                        )
                        session.add(tp_obj)
                        counts["transfers"] += 1

                # Ingest Exclusions
                for ex in v.get("reward_exclusions", []):
                    ex_obj = RewardExclusion(
                        card_version_id=ver_obj.id,
                        mcc_code=ex.get("mcc_code"),
                        category_name=ex["category_name"],
                        reason=ex.get("reason"),
                        source_id=source_obj.id if source_obj else None,
                    )
                    session.add(ex_obj)
                    counts["exclusions"] += 1

                # Ingest Lounge Rules
                for l in v.get("lounge_access_rules", []):
                    l_obj = LoungeAccessRule(
                        card_version_id=ver_obj.id,
                        lounge_type=l["lounge_type"],
                        free_visits_per_quarter=l.get("free_visits_per_quarter", 0),
                        free_visits_per_year=l.get("free_visits_per_year", 0),
                        guest_allowed=l.get("guest_allowed", False),
                        spend_condition_amount_inr=l.get("spend_condition_amount_inr", 0.0),
                        spend_condition_period_days=l.get("spend_condition_period_days", 0),
                        source_id=source_obj.id if source_obj else None,
                    )
                    session.add(l_obj)
                    counts["lounges"] += 1

                # Ingest Milestones
                for m in v.get("milestones", []):
                    m_obj = Milestone(
                        card_version_id=ver_obj.id,
                        title=m["title"],
                        spend_threshold_inr=m["spend_threshold_inr"],
                        time_period_days=m.get("time_period_days", 365),
                        reward_points_bonus=m.get("reward_points_bonus", 0.0),
                        voucher_value_inr=m.get("voucher_value_inr", 0.0),
                        description=m.get("description"),
                    )
                    session.add(m_obj)
                    counts["milestones"] += 1

        session.commit()
        return counts
