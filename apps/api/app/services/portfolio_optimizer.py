"""
Personal Portfolio & Spending Optimizer
Calculates current vs optimal category card routing across user's existing cards,
identifies unused perks, and computes incremental annual value of adding a new card.
"""

from typing import Dict, List, Any
from sqlalchemy.orm import Session
from app.models.card import Card, CardVersion
from app.services.reward_math import estimate, normalize_spending, NOTICE


class PortfolioOptimizerService:
    def __init__(self, session: Session):
        self.session = session

    def optimize_portfolio(
        self,
        existing_card_slugs: List[str],
        monthly_spending: Dict[str, float]
    ) -> Dict[str, Any]:
        existing_cards = self.session.query(Card).filter(Card.slug.in_(existing_card_slugs)).all()
        if not existing_cards:
            return {"error": "No valid existing cards provided."}

        versions = []
        for c in existing_cards:
            v = next((ver for ver in c.versions if ver.is_current), None)
            if v:
                versions.append((c, v))

        monthly_spending = normalize_spending(monthly_spending)
        allocated = {c.slug: {} for c, v in versions if v.reward_program}
        total_monthly_spend = sum(monthly_spending.values())
        annual_spend = total_monthly_spend * 12

        category_routing = {}
        total_optimized_monthly_value = 0.0

        for cat, amount in monthly_spending.items():
            cat_upper = cat.upper()
            best_card_name = None
            best_card_slug = None
            best_val = -1.0
            best_rate = 0.0

            for card, v in versions:
                rp = v.reward_program
                if not rp:
                    continue
                previous = allocated[card.slug]
                before = estimate(v, previous)["annual_reward"]
                after = estimate(v, {**previous, cat: amount})["annual_reward"]
                val_inr = max(0, (after - before) / 12)
                rate = val_inr / amount * 100 if amount else 0
                if val_inr > best_val:
                    best_val = val_inr
                    best_rate = rate
                    best_card_name = card.name
                    best_card_slug = card.slug

            if best_card_slug and best_val > 0:
                allocated[best_card_slug][cat] = amount
            category_routing[cat] = {
                "monthly_spend_inr": amount,
                "best_card_to_use": best_card_name or "Cash / Any Card",
                "card_slug": best_card_slug,
                "effective_reward_rate_percent": round(best_rate, 2),
                "monthly_reward_value_inr": round(max(0, best_val), 2)
            }
            total_optimized_monthly_value += max(0, best_val)

        total_annual_fees = sum(v.annual_fee for _, v in versions)
        optimized_annual_rewards = total_optimized_monthly_value * 12
        net_portfolio_annual_value = optimized_annual_rewards - total_annual_fees

        return {
            "total_portfolio_cards": len(versions),
            "monthly_spending_total_inr": total_monthly_spend,
            "annual_spending_total_inr": annual_spend,
            "total_annual_fees_inr": total_annual_fees,
            "optimized_annual_rewards_inr": round(optimized_annual_rewards, 2),
            "net_portfolio_annual_value_inr": round(net_portfolio_annual_value, 2),
            "best_card_per_category": category_routing,
            "method": "greedy marginal base-reward allocation",
            "estimate_notice": NOTICE
        }
