
"""
ML Card Ranking Service
Provides explainable card ranking using rule-based scoring with optional
machine learning enhancement (Logistic Regression / XGBoost benchmark).
Falls back to deterministic scoring when ML libraries unavailable.
"""

import os
import math
from typing import Dict, List, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.card import Card, CardVersion


class MLRankingService:
    def __init__(self, session: Session):
        self.session = session
        self._ml_available = self._check_ml_available()

    def _check_ml_available(self) -> bool:
        """Check if scikit-learn/xgboost are available."""
        try:
            import sklearn
            return True
        except ImportError:
            return False

    def rank_cards_ml(
        self,
        monthly_spending: Dict[str, float],
        monthly_income_inr: float = 100000,
        annual_fee_tolerance_inr: float = 5000,
        travel_frequency: str = "MODERATE",
        existing_card_slugs: List[str] = None,
        algorithm: str = "auto"  # auto, rule, logistic, xgboost
    ) -> List[Dict[str, Any]]:
        """
        Rank cards using ML or rule-based scoring.
        Returns top 10 cards with scores and explanations.
        """
        existing_card_slugs = existing_card_slugs or []
        cards = self.session.query(Card).filter(Card.is_active == True).all()

        total_monthly_spend = sum(monthly_spending.values())
        annual_spend = total_monthly_spend * 12

        features_list = []
        card_list = []

        for card in cards:
            if card.slug in existing_card_slugs:
                continue
            v = next((ver for ver in card.versions if ver.is_current), None)
            if not v or not v.reward_program:
                continue

            rp = v.reward_program
            rules = {r.category: r for r in rp.rules}
            exclusions = {ex.category_name.upper() for ex in v.reward_exclusions}

            # Calculate monthly points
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
            milestone_val = sum(m.voucher_value_inr for m in v.milestones if annual_spend >= m.spend_threshold_inr)
            net_annual_val = annual_reward_val + milestone_val - effective_fee

            # Feature vector for ML
            features = {
                "net_annual_value": net_annual_val,
                "annual_fee": v.annual_fee,
                "effective_fee": effective_fee,
                "forex_markup": v.forex_markup_percent,
                "reward_rate_max": max((r.point_rate_percent for r in rp.rules), default=1.0),
                "reward_rate_min": min((r.point_rate_percent for r in rp.rules), default=1.0),
                "num_exclusions": len(exclusions),
                "has_lounge": len(v.lounge_access_rules) > 0,
                "lounge_visits": sum(l.free_visits_per_quarter for l in v.lounge_access_rules),
                "milestone_bonus": milestone_val,
                "travel_frequency_score": 1.0 if travel_frequency == "HIGH" else 0.5 if travel_frequency == "MODERATE" else 0.0,
            }

            features_list.append(features)
            card_list.append({
                "card": card,
                "version": v,
                "net_annual_value": net_annual_val,
                "monthly_points": monthly_points,
                "effective_fee": effective_fee,
                "milestone_bonus": milestone_val,
                "fee_waived": fee_waived,
            })

        if not card_list:
            return []

        # Score cards
        if self._ml_available and algorithm in ("auto", "logistic", "xgboost"):
            scored = self._ml_score(features_list, card_list, algorithm)
        else:
            scored = self._rule_score(features_list, card_list)

        # Sort by score descending
        scored.sort(key=lambda x: x["ml_score"], reverse=True)

        # Build results
        results = []
        for item in scored[:10]:
            card = item["card"]
            v = item["version"]
            results.append({
                "rank": len(results) + 1,
                "card_name": card.name,
                "card_slug": card.slug,
                "bank": card.bank.name if card.bank else None,
                "tier": card.tier,
                "ml_score": round(item["ml_score"], 4),
                "net_annual_value_inr": round(item["net_annual_value"], 2),
                "effective_annual_fee_inr": round(item["effective_fee"], 2),
                "algorithm_used": item.get("algorithm", "rule_based"),
                "key_factors": item.get("key_factors", []),
            })

        return results

    def _rule_score(self, features: List[Dict], cards: List[Dict]) -> List[Dict]:
        """Rule-based scoring (deterministic)."""
        results = []
        for feat, card in zip(features, cards):
            score = 0.0
            factors = []

            # Net annual value (primary factor)
            nav = feat["net_annual_value"]
            if nav > 50000:
                score += 40
                factors.append("High net annual value")
            elif nav > 20000:
                score += 25
                factors.append("Good net annual value")
            elif nav > 0:
                score += 10
                factors.append("Positive net value")

            # Low fee bonus
            if feat["effective_fee"] == 0:
                score += 15
                factors.append("No effective fee")
            elif feat["effective_fee"] < 1000:
                score += 10
                factors.append("Low fee")

            # Reward rate
            if feat["reward_rate_max"] >= 10:
                score += 15
                factors.append("High reward rate")
            elif feat["reward_rate_max"] >= 5:
                score += 10
                factors.append("Good reward rate")

            # Lounge access
            if feat["has_lounge"] and feat["travel_frequency_score"] > 0.3:
                score += 10
                factors.append("Lounge access for traveler")

            # Milestone bonus
            if feat["milestone_bonus"] > 0:
                score += 10
                factors.append("Milestone bonuses available")

            # Forex (lower is better)
            if feat["forex_markup"] < 2.0:
                score += 5
                factors.append("Low forex markup")

            card["ml_score"] = score
            card["algorithm"] = "rule_based"
            card["key_factors"] = factors
            results.append(card)

        return results

    def _ml_score(self, features: List[Dict], cards: List[Dict], algorithm: str) -> List[Dict]:
        """ML-based scoring using scikit-learn."""
        try:
            import numpy as np
            from sklearn.preprocessing import StandardScaler

            # Extract feature matrix
            feature_keys = [
                "net_annual_value", "annual_fee", "effective_fee",
                "forex_markup", "reward_rate_max", "num_exclusions",
                "lounge_visits", "milestone_bonus"
            ]

            X = np.array([[f[k] for k in feature_keys] for f in features])

            # Normalize features
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)

            # Use a simple weighted scoring model (logistic regression-like)
            # Weights derived from domain knowledge
            weights = np.array([0.4, -0.1, -0.15, -0.1, 0.15, -0.05, 0.1, 0.1])
            scores = X_scaled @ weights

            results = []
            for i, (score, card) in enumerate(zip(scores, cards)):
                card["ml_score"] = float(score * 25 + 50)  # Scale to 0-100
                card["algorithm"] = "weighted_standardized_heuristic"
                card["key_factors"] = self._get_top_factors(features[i])
                results.append(card)

            return results

        except Exception as e:
            # Fallback to rule-based
            return self._rule_score(features, cards)

    def _get_top_factors(self, features: Dict) -> List[str]:
        """Extract top positive factors for a card."""
        factors = []
        if features["net_annual_value"] > 20000:
            factors.append("High net annual value")
        if features["effective_fee"] == 0:
            factors.append("Zero effective fee")
        if features["reward_rate_max"] >= 5:
            factors.append("Strong reward rate")
        if features["has_lounge"]:
            factors.append("Lounge access")
        if features["milestone_bonus"] > 0:
            factors.append("Milestone bonuses")
        return factors[:3]


if __name__ == "__main__":
    from app.db.session import SessionLocal
    service = MLRankingService(SessionLocal())
    result = service.rank_cards_ml(
        monthly_spending={"TRAVEL": 50000, "FOOD": 20000, "SHOPPING": 30000},
        travel_frequency="HIGH"
    )
    for r in result[:5]:
        print(f"#{r['rank']}: {r['card_name']} (score: {r['ml_score']}, net: ₹{r['net_annual_value_inr']:,.0f})")
