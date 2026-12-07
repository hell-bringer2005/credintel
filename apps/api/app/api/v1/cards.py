from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.session import get_db
from app.models.card import Card, CardVersion
from app.models.bank import Bank, CardNetwork
from app.services.catalogue_metadata import catalogue_metadata

router = APIRouter()

@router.get("", summary="List & Filter Credit Cards")
def list_cards(
    bank: Optional[str] = Query(None, description="Bank code e.g. HDFC, ICICI, AXIS"),
    tier: Optional[str] = Query(None, description="Card tier e.g. ULTRA_PREMIUM, PREMIUM, MID_TIER"),
    network: Optional[str] = Query(None, description="Network code e.g. VISA, MASTERCARD, RUPAY"),
    db: Session = Depends(get_db)
):
    query = db.query(Card)
    if bank:
        query = query.join(Bank).filter(Bank.code == bank.upper())
    if tier:
        query = query.filter(Card.tier == tier.upper())
    
    if network:
        query = query.join(CardNetwork).filter(CardNetwork.code == network.upper())
    cards = query.all()
    results = []
    metadata = catalogue_metadata()
    for c in cards:
        current_version = next((v for v in c.versions if v.is_current), None)
        results.append({
            "id": c.id,
            "name": c.name,
            "slug": c.slug,
            "bank_name": c.bank.name if c.bank else None,
            "bank_code": c.bank.code if c.bank else None,
            "network_name": c.network.name if c.network else None,
            "tier": c.tier,
            "target_segment": c.target_segment,
            "data_source": "third_party_estimate" if c.slug in metadata else "seed_snapshot",
            "current_version": {
                "version_name": current_version.version_name,
                "joining_fee": current_version.joining_fee,
                "annual_fee": current_version.annual_fee,
                "forex_markup_percent": current_version.forex_markup_percent if current_version.forex_markup_percent >= 0 else None,
                "fee_waiver_threshold": current_version.fee_waiver_spend_threshold,
                "reward_program_name": current_version.reward_program.program_name if current_version and current_version.reward_program else None
            } if current_version else None
        })
    return {"total": len(results), "cards": results}


@router.get("/{slug}", summary="Get Detailed Card Specification with Provenance")
def get_card_by_slug(slug: str, db: Session = Depends(get_db)):
    card = db.query(Card).filter_by(slug=slug).first()
    if not card:
        raise HTTPException(status_code=404, detail=f"Card with slug '{slug}' not found.")
    
    current_version = next((v for v in card.versions if v.is_current), None)
    if not current_version:
        raise HTTPException(status_code=404, detail="Active card version not found.")

    rp = current_version.reward_program
    rules = []
    if rp:
        for r in rp.rules:
            rules.append({
                "rule_type": r.rule_type,
                "category": r.category,
                "multiplier": r.multiplier,
                "point_rate_percent": r.point_rate_percent,
                "cap_points": r.cap_points,
                "cap_period": r.cap_period,
                "channel": r.channel,
                "provenance": {
                    "source_name": r.source.name,
                    "url": r.source.url,
                    "verification_status": r.source.verification_status,
                    "confidence_score": r.source.confidence_score
                } if r.source else None
            })

    exclusions = []
    for ex in current_version.reward_exclusions:
        exclusions.append({
            "category": ex.category_name,
            "mcc_code": ex.mcc_code,
            "reason": ex.reason
        })

    lounges = []
    for l in current_version.lounge_access_rules:
        lounges.append({
            "lounge_type": l.lounge_type,
            "free_visits_per_quarter": l.free_visits_per_quarter,
            "guest_allowed": l.guest_allowed,
            "spend_condition_amount_inr": l.spend_condition_amount_inr
        })

    return {
        "id": card.id,
        "name": card.name,
        "slug": card.slug,
        "bank": card.bank.name if card.bank else None,
        "network": card.network.name if card.network else None,
        "tier": card.tier,
        "fees": {
            "joining_fee": current_version.joining_fee,
            "annual_fee": current_version.annual_fee,
            "renewal_fee": current_version.renewal_fee,
            "fee_waiver_threshold": current_version.fee_waiver_spend_threshold,
            "forex_markup_percent": current_version.forex_markup_percent if current_version.forex_markup_percent >= 0 else None
        },
        "reward_program": {
            "program_name": rp.program_name if rp else None,
            "currency_name": rp.currency_name if rp else None,
            "point_monetary_value_inr": rp.point_monetary_value_inr if rp else 0,
            "rules": rules
        },
        "exclusions": exclusions,
        "lounges": lounges
    }
