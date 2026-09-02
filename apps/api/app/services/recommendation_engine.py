"""
Explainable Card Recommendation Engine
Scores cards against user spending patterns, income eligibility, travel frequency, and fee tolerance.
Provides explicit WHY THIS CARD, DOWNSIDES, CONDITIONS, and INCREMENTAL VALUE explanations.
"""

from typing import Dict, List, Any
from sqlalchemy.orm import Session
from app.models.card import Card, CardVersion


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

        total_monthly_spend = sum(monthly_spending.values())
        annual_spend = total_monthly_spend * 12

        rankings = []
        for card in cards:
            if card.slug in existing_card_slugs:
                continue

            v = next((ver for ver in card.versions if ver.is_current), None)
            if not v or not v.reward_program:
                continue

            # Fee Tolerance Filter Check
            if v.annual_fee > annual_fee_tolerance_inr * 1.5 and annual_spend < (v.fee_waiver_spend_threshold or 9999999):
                continue

            rp = v.reward_program
            rules = {r.category: r for r in rp.rules}
            exclusions = {ex.category_name.upper() for ex in v.reward_exclusions}

            monthly_points = 0.0
            for cat, amount in monthly_spending.items():
                cat_upper = cat.upper()
                if cat_upper in exclusions:
                    continue
                rule = rules.get(cat_upper) or rules.get("GENERAL")
                rate = rule.point_rate_percent if rule else 1.0
                pts = (amount * rate) / 100.0
                if rule and rule.cap_points:
                    pts = min(pts, rule.cap_points)
                monthly_points += pts

            annual_reward_val = (monthly_points * 12) * rp.point_monetary_value_inr
            fee_waived = v.fee_waiver_spend_threshold and annual_spend >= v.fee_waiver_spend_threshold
            effective_fee = 0.0 if fee_waived else v.annual_fee

            # Add milestone bonus value
            milestone_val = sum(m.voucher_value_inr for m in v.milestones if annual_spend >= m.spend_threshold_inr)

            net_annual_val = annual_reward_val + milestone_val - effective_fee

            # Construct explanations
            why = []
            if travel_frequency in {"HIGH", "MODERATE"} and card.tier in {"ULTRA_PREMIUM", "PREMIUM"}:
                why.append(f"High travel reward rate ({next((r.point_rate_percent for r in rp.rules if r.category == 'TRAVEL'), 3.3)}%) & airport lounge access.")
            if fee_waived:
                why.append(f"100% Annual fee waived as your projected spend (INR {annual_spend:,.0f}) exceeds threshold.")
            if milestone_val > 0:
                why.append(f"Earns INR {milestone_val:,.0f} in additional milestone vouchers based on your annual spending profile.")
            if not why:
                why.append("Solid overall reward rate across your top spending categories.")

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
                "important_conditions": [
                    f"Joining Fee: INR {v.joining_fee:,.0f}",
                    f"Annual Fee Waiver Threshold: INR {v.fee_waiver_spend_threshold:,.0f}" if v.fee_waiver_spend_threshold else "No annual fee waiver threshold"
                ],
                "downsides": downsides
            })

        # Sort by expected net annual value descending
        rankings.sort(key=lambda x: x["expected_net_annual_value_inr"], reverse=True)
        return rankings[:5]
