from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.db.session import get_db
from app.models.card import Card

router = APIRouter()

@router.get("", summary="Compare Multiple Cards Side-by-Side")
def compare_cards(
    slugs: List[str] = Query(..., description="List of card slugs to compare (e.g. ?slugs=hdfc-infinia-metal&slugs=sbi-cashback-card)"),
    db: Session = Depends(get_db)
):
    if len(slugs) < 2:
        raise HTTPException(status_code=400, detail="At least 2 card slugs are required for comparison.")

    cards = db.query(Card).filter(Card.slug.in_(slugs)).all()
    if len(cards) != len(set(slugs)) or len(cards) < 2:
        raise HTTPException(status_code=404, detail="No matching cards found.")

    comparison_matrix = []
    for c in cards:
        current_version = next((v for v in c.versions if v.is_current), None)
        rp = current_version.reward_program if current_version else None
        
        comparison_matrix.append({
            "name": c.name,
            "slug": c.slug,
            "bank": c.bank.name if c.bank else None,
            "tier": c.tier,
            "joining_fee": current_version.joining_fee if current_version else 0,
            "annual_fee": current_version.annual_fee if current_version else 0,
            "forex_markup_percent": current_version.forex_markup_percent if current_version and current_version.forex_markup_percent >= 0 else None,
            "fee_waiver_threshold": current_version.fee_waiver_spend_threshold if current_version else 0,
            "reward_currency": rp.currency_name if rp else "None",
            "point_value_inr": rp.point_monetary_value_inr if rp else 0,
            "exclusions_count": len(current_version.reward_exclusions) if current_version else 0,
            "domestic_lounge_visits": next((l.free_visits_per_quarter for l in current_version.lounge_access_rules if l.lounge_type == "AIRPORT_DOMESTIC"), 0) if current_version else 0
        })

    return {
        "compared_cards_count": len(comparison_matrix),
        "comparison": comparison_matrix
    }
