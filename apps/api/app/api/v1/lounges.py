"""
Lounges, Offers & Milestones API
Provides dedicated endpoints for lounge access, temporary offers, and milestone tracking.
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.session import get_db
from app.models.card import Card, CardVersion
from app.models.benefit import LoungeAccessRule, Milestone, Offer

# Create separate routers for each endpoint to avoid conflicts
lounges_router = APIRouter()
milestones_router = APIRouter()
offers_router = APIRouter()


@lounges_router.get("/", summary="List All Lounge Access Rules")
def list_lounges(
    card_slug: Optional[str] = Query(None, description="Filter by card slug"),
    lounge_type: Optional[str] = Query(None, description="Filter by type: AIRPORT_DOMESTIC, AIRPORT_INTL, RAILWAY"),
    db: Session = Depends(get_db)
):
    query = db.query(LoungeAccessRule).join(CardVersion).join(Card)
    if card_slug:
        query = query.filter(Card.slug == card_slug)
    if lounge_type:
        query = query.filter(LoungeAccessRule.lounge_type == lounge_type.upper())

    rules = query.all()
    return {
        "total": len(rules),
        "lounges": [
            {
                "card_name": r.card_version.card.name if r.card_version and r.card_version.card else None,
                "card_slug": r.card_version.card.slug if r.card_version and r.card_version.card else None,
                "lounge_type": r.lounge_type,
                "free_visits_per_quarter": r.free_visits_per_quarter,
                "free_visits_per_year": r.free_visits_per_year,
                "guest_allowed": r.guest_allowed,
                "guest_charge_inr": r.guest_charge_inr,
                "spend_condition_amount_inr": r.spend_condition_amount_inr,
                "spend_condition_period_days": r.spend_condition_period_days,
                "notes": r.notes,
            }
            for r in rules
        ]
    }


@milestones_router.get("/", summary="List All Spend Milestones")
def list_milestones(
    card_slug: Optional[str] = Query(None, description="Filter by card slug"),
    db: Session = Depends(get_db)
):
    query = db.query(Milestone).join(CardVersion).join(Card)
    if card_slug:
        query = query.filter(Card.slug == card_slug)

    milestones = query.all()
    return {
        "total": len(milestones),
        "milestones": [
            {
                "card_name": m.card_version.card.name if m.card_version and m.card_version.card else None,
                "card_slug": m.card_version.card.slug if m.card_version and m.card_version.card else None,
                "title": m.title,
                "spend_threshold_inr": m.spend_threshold_inr,
                "time_period_days": m.time_period_days,
                "reward_points_bonus": m.reward_points_bonus,
                "voucher_value_inr": m.voucher_value_inr,
                "description": m.description,
            }
            for m in milestones
        ]
    }


@offers_router.get("/", summary="List Active Merchant Offers")
def list_offers(
    card_slug: Optional[str] = Query(None),
    merchant: Optional[str] = Query(None),
    active_only: bool = Query(True),
    db: Session = Depends(get_db)
):
    query = db.query(Offer).join(Card)
    if card_slug:
        query = query.filter(Card.slug == card_slug)
    if merchant:
        query = query.filter(Offer.merchant_name.ilike(f"%{merchant}%"))
    if active_only:
        query = query.filter(Offer.is_active == True)

    offers = query.all()
    return {
        "total": len(offers),
        "offers": [
            {
                "card_name": o.card.name if o.card else None,
                "card_slug": o.card.slug if o.card else None,
                "merchant_name": o.merchant_name,
                "offer_type": o.offer_type,
                "min_spend_inr": o.min_spend_inr,
                "max_discount_inr": o.max_discount_inr,
                "discount_percent": o.discount_percent,
                "start_date": str(o.start_date),
                "end_date": str(o.end_date),
                "terms_summary": o.terms_summary,
                "is_active": o.is_active,
            }
            for o in offers
        ]
    }
