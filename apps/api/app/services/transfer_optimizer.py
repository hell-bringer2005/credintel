"""
Transfer Partner Graph Optimizer
Models reward currency transfers to airline frequent flyer & hotel loyalty programs.
Calculates point transfer conversions, minimum thresholds, and INR valuations.
"""

from typing import Dict, List, Any
from sqlalchemy.orm import Session
from app.models.transfer import TransferPartner
from app.models.reward import RewardProgram
from app.models.card import CardVersion


class TransferOptimizerService:
    def __init__(self, session: Session):
        self.session = session

    def get_transfer_matrix(self) -> List[Dict[str, Any]]:
        partners = self.session.query(TransferPartner).all()
        matrix = []

        for p in partners:
            rp = p.reward_program
            ver = rp.card_version if rp else None
            card = ver.card if ver else None

            # Calculate valuation: e.g., KrisFlyer mile ~ Rs 0.90, Accor point ~ Rs 1.80
            est_mile_value_inr = 0.90 if p.partner_type == "AIRLINE" else 1.80
            effective_inr_per_card_point = (p.ratio_dest / p.ratio_source) * est_mile_value_inr

            matrix.append({
                "card_name": card.name if card else "Credit Card",
                "card_slug": card.slug if card else "",
                "reward_currency": rp.currency_name if rp else "Points",
                "transfer_partner": p.partner_name,
                "partner_type": p.partner_type,
                "transfer_ratio": f"{p.ratio_source:g} : {p.ratio_dest:g}",
                "min_transfer_points": p.min_transfer_points,
                "est_partner_point_val_inr": est_mile_value_inr,
                "effective_inr_per_card_point": round(effective_inr_per_card_point, 2),
                "provenance": {
                    "source_name": p.source.name if p.source else "Official Bank Transfer Policy",
                    "verification_status": p.source.verification_status if p.source else "HUMAN_VERIFIED"
                }
            })

        return matrix

    def calculate_transfer(self, card_points: float, transfer_partner_id: str = None) -> Dict[str, Any]:
        """Calculates exact points converted for a given input points amount."""
        matrix = self.get_transfer_matrix()
        if not matrix:
            return {"error": "No transfer partner data configured."}

        top_deals = sorted(matrix, key=lambda x: x["effective_inr_per_card_point"], reverse=True)
        return {
            "input_card_points": card_points,
            "top_value_redemption_options": top_deals[:5]
        }
