"""
Gemini AI API endpoints
Handles: card info search, reward explanation, policy analysis
"""

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from app.db.session import get_db
from app.services.gemini import gemini_service

router = APIRouter()


class GeminiCardSearch(BaseModel):
    card_name: str = Field(..., json_schema_extra={"example": "HDFC Infinia Metal"})


class GeminiRewardExplain(BaseModel):
    card_data: Dict[str, Any]
    monthly_spending: Dict[str, float]


class GeminiPolicyRequest(BaseModel):
    text: str = Field(min_length=10, max_length=200000)
    card_name: str = Field(default="Unknown Card", max_length=150)
    cloud_ai: bool = False


@router.post("/search-card", summary="Search for card info using Gemini AI")
def search_card_info(req: GeminiCardSearch):
    """
    Use Gemini to search for current card information.
    Useful when card is not in the local database.
    """
    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured. Set GEMINI_API_KEY in .env")
    
    result = gemini_service.search_card_info(req.card_name)
    if not result:
        raise HTTPException(status_code=404, detail="Could not find card information.")
    return result


@router.post("/explain-rewards", summary="Explain reward calculation in simple language")
def explain_rewards(req: GeminiRewardExplain):
    """
    Generate natural language explanation of how rewards are calculated.
    """
    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured.")
    
    explanation = gemini_service.explain_reward_calculation(
        req.card_data, req.monthly_spending
    )
    return {"explanation": explanation}


@router.post("/analyze-policy-text", summary="Analyze raw policy text with Gemini")
def analyze_policy_text(req: GeminiPolicyRequest):
    """
    Analyze pasted policy text (or raw PDF text) using Gemini.
    """
    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured.")
    
    if not req.cloud_ai:
        raise HTTPException(status_code=400, detail="Explicit cloud AI consent required.")
    result = gemini_service.extract_policy_from_text(req.text)
    return result


@router.get("/status", summary="Check Gemini API status")
def gemini_status():
    """Check if Gemini API is configured and available."""
    return {
        "available": gemini_service.available,
        "model": gemini_service.model,
        "configured": bool(gemini_service.api_key),
    }
