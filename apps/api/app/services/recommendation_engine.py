"""
Explainable Card Recommendation Engine
Scores cards against user spending patterns, income eligibility, travel frequency, and fee tolerance.
Provides explicit WHY THIS CARD, DOWNSIDES, CONDITIONS, and INCREMENTAL VALUE explanations.
"""

from typing import Dict, List, Any
from sqlalchemy.orm import Session
from app.models.card import Card, CardVersion
from app.services.reward_math import estimate, normalize_spending, NOTICE
from app.services.catalogue_metadata import catalogue_metadata


class RecommendationEngine:
    def __init__(self, session: Session):
        self.session = session

    def recommend_cards(
        self,
        monthly_spending: Dict[str, float],
        monthly_income_inr: float = 100000,
        annual_fee_tolerance_inr: float = 5000,
        travel_frequency: str = "MODERATE",  # HIGH, MODERATE, LOW
        existing_card_slugs: List[str] = None
    ) -> List[Dict[str, Any]]:
        existing_card_slugs = existing_card_slugs or []
        cards = self.session.query(Card).filter(Card.is_active == True).all()

        monthly_spending = normalize_spending(monthly_spending)
        total_monthly_spend = sum(monthly_spending.values())
        annual_spend = total_monthly_spend * 12

        rankings = []
        for card in cards:
            if card.slug in existing_card_slugs:
                continue

            v = next((ver for ver in card.versions if ver.is_current), None)
            if not v or not v.reward_program:
                continue

            meta = catalogue_metadata().get(card.slug, {})
            salary = meta.get("minSalaryRs")
            if salary and monthly_income_inr < float(salary):
                continue
            if v.annual_fee > annual_fee_tolerance_inr:
                continue
            rp = v.reward_program
            exclusions = {ex.category_name.upper() for ex in v.reward_exclusions}
            e = estimate(v, monthly_spending)
            annual_reward_val = e["annual_reward"]
            effective_fee = e["effective_fee"]
            fee_waived = False
            milestone_val = 0.0
            net_annual_val = e["net"]
            # Construct explanations
            why = []
            if travel_frequency in {"HIGH", "MODERATE"} and v.lounge_access_rules:
                why.append("Lounge access rules are available; verify qualifying spend.")
            if fee_waived:
                why.append(f"100% Annual fee waived as your projected spend (INR {annual_spend:,.0f}) exceeds threshold.")
            if milestone_val > 0:
                why.append(f"Earns INR {milestone_val:,.0f} in additional milestone vouchers based on your annual spending profile.")
            if not why:
                why.append("Ranked by estimated base rewards less annual fee.")

            downsides = []
            if exclusions:
                downsides.append(f"Excludes rewards on categories: {', '.join(list(exclusions)[:3])}.")
            if v.annual_fee > 0 and not fee_waived:
                downsides.append(f"Net annual fee of INR {v.annual_fee:,.0f} applies.")
            if v.forex_markup_percent > 3.0:
                downsides.append(f"Standard forex markup of {v.forex_markup_percent}%.")

            rankings.append({
                "card_name": card.name,
                "card_slug": card.slug,
                "bank": card.bank.name if card.bank else None,
                "tier": card.tier,
                "annual_reward_value_inr": round(annual_reward_val, 2),
                "milestone_bonus_inr": round(milestone_val, 2),
                "effective_annual_fee_inr": round(effective_fee, 2),
                "expected_net_annual_value_inr": round(net_annual_val, 2),
                "why_this_card": why,
                "eligibility_status": "income_threshold_met" if salary else "income_threshold_unknown",
                "estimate_notice": NOTICE,
                "important_conditions": [
                    f"Joining Fee: INR {v.joining_fee:,.0f}",
                    f"Annual Fee Waiver Threshold: INR {v.fee_waiver_spend_threshold:,.0f}" if v.fee_waiver_spend_threshold else "No annual fee waiver threshold"
                ],
                "downsides": downsides
            })

        # Sort by expected net annual value descending
        rankings.sort(key=lambda x: x["expected_net_annual_value_inr"], reverse=True)
        return rankings[:5]
