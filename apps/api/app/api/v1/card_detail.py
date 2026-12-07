"""
Enhanced Card Detail with AI Pros/Cons
Uses manual data first, then Gemini AI fallback
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from app.db.session import get_db
from app.models.card import Card, CardVersion
from app.models.reward import RewardProgram, RewardRule, RewardExclusion
from app.models.benefit import LoungeAccessRule, Milestone
from app.services.gemini import gemini_service
from app.services.card_pros_cons import get_card_pros_cons

router = APIRouter()


@router.get("/{slug}/full", summary="Get Full Card Detail with Pros/Cons")
def get_card_full_detail(slug: str, db: Session = Depends(get_db)):
    """
    Enhanced card detail including:
    - Basic card info + fees
    - Reward program + rules
    - Lounge access rules
    - Milestones
    - AI-generated pros/cons (manual data + Gemini fallback)
    """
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
            "free_visits_per_year": l.free_visits_per_year,
            "guest_allowed": l.guest_allowed,
            "guest_charge_inr": l.guest_charge_inr,
            "spend_condition_amount_inr": l.spend_condition_amount_inr,
            "spend_condition_period_days": l.spend_condition_period_days,
            "notes": l.notes,
        })

    milestones = []
    for m in current_version.milestones:
        milestones.append({
            "title": m.title,
            "spend_threshold_inr": m.spend_threshold_inr,
            "time_period_days": m.time_period_days,
            "reward_points_bonus": m.reward_points_bonus,
            "voucher_value_inr": m.voucher_value_inr,
            "description": m.description,
        })

    # Build card data for Gemini
    card_data = {
        "name": card.name,
        "bank": card.bank.name if card.bank else None,
        "network": card.network.name if card.network else None,
        "tier": card.tier,
        "annual_fee": current_version.annual_fee,
        "joining_fee": current_version.joining_fee,
        "renewal_fee": current_version.renewal_fee,
        "fee_waiver_threshold": current_version.fee_waiver_spend_threshold,
        "forex_markup_percent": current_version.forex_markup_percent if current_version.forex_markup_percent >= 0 else None,
        "apr_percent": current_version.apr_percent if current_version.apr_percent >= 0 else None,
        "reward_program": rp.program_name if rp else None,
        "reward_currency": rp.currency_name if rp else None,
        "point_value_inr": rp.point_monetary_value_inr if rp else None,
        "reward_rules": rules,
        "exclusions": exclusions,
        "lounges": lounges,
        "milestones": milestones,
    }

    # Get pros/cons: manual data first, then Gemini fallback
    ai_insights = get_card_pros_cons(slug, card_data)
    
    if not ai_insights and gemini_service.available:
        # Fallback to Gemini if no manual data
        ai_insights = gemini_service.generate_pros_cons(card_data)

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
            "forex_markup_percent": current_version.forex_markup_percent if current_version.forex_markup_percent >= 0 else None,
            "apr_percent": current_version.apr_percent if current_version.apr_percent >= 0 else None,
        },
        "reward_program": {
            "program_name": rp.program_name if rp else None,
            "currency_name": rp.currency_name if rp else None,
            "point_monetary_value_inr": rp.point_monetary_value_inr if rp else 0,
            "rules": rules,
        },
        "exclusions": exclusions,
        "lounges": lounges,
        "milestones": milestones,
        "ai_insights": ai_insights,
    }
