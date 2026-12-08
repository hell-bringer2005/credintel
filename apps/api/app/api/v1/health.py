from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.session import get_db

router = APIRouter()

@router.get("/health", summary="System Health & DB Connectivity Check")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        raise HTTPException(status_code=503, detail="Database unavailable.")
        
    return {
        "status": "ok",
        "database": db_status,
        "service": "Indian Credit Card Intelligence Platform API",
        "version": "1.0.0"
    }
