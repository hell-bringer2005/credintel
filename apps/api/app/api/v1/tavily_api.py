"""
Tavily Search API
Provides live web search for offers, card info, and policy data
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from app.db.session import get_db
from app.services.tavily import tavily_service

router = APIRouter()


@router.get("/offers", summary="Search live offers for a card")
def search_live_offers(
    card_name: str = Query(..., description="Card name e.g. HDFC Infinia Metal"),
    db: Session = Depends(get_db)
):
    """
    Search for live ongoing offers for a specific credit card.
    Uses Tavily API to search the web for current offers.
    """
    offers, source = tavily_service.search_card_offers_with_fallback(card_name)
    return {
        "card_name": card_name,
        "offers": offers,
        "total": len(offers),
        "source": source,
        "live": False,
        "notice": "Web search results; offer validity is unverified" if source == "tavily" else "Fallback results; verify current issuer terms before relying on them."
    }


@router.get("/card-info", summary="Search for card information")
def search_card_info(
    card_name: str = Query(..., description="Card name e.g. HDFC Infinia Metal"),
    db: Session = Depends(get_db)
):
    """
    Search for current card information from the web.
    Uses Tavily API to get up-to-date card details.
    """
    if not tavily_service.available:
        raise HTTPException(status_code=503, detail="Tavily API not configured.")
    
    info = tavily_service.search_card_info(card_name)
    return info


@router.get("/lounges", summary="Search for lounge access in a city")
def search_lounges(
    city: str = Query(..., description="City name e.g. Delhi"),
    card_name: str = Query(..., description="Card name"),
    db: Session = Depends(get_db)
):
    """
    Search for airport lounge access in a specific city for a card.
    """
    if not tavily_service.available:
        raise HTTPException(status_code=503, detail="Tavily API not configured.")
    
    lounges = tavily_service.search_lounges(city, card_name)
    return {
        "city": city,
        "card_name": card_name,
        "lounges": lounges,
        "total": len(lounges)
    }


@router.get("/policy-updates", summary="Search for recent policy changes")
def search_policy_updates(
    card_name: str = Query(..., description="Card name"),
    db: Session = Depends(get_db)
):
    """
    Search for recent policy changes or updates for a card.
    """
    if not tavily_service.available:
        raise HTTPException(status_code=503, detail="Tavily API not configured.")
    
    updates = tavily_service.search_policy_update(card_name)
    return updates


@router.get("/status", summary="Check Tavily API status")
def tavily_status():
    """Check if Tavily API is configured and available."""
    return {
        "available": tavily_service.available,
        "configured": bool(tavily_service.api_key),
    }
