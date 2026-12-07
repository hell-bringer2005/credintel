from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.transfer_optimizer import TransferOptimizerService

router = APIRouter()

@router.get("", summary="List All Airline & Hotel Transfer Partner Ratios")
def list_transfer_partners(db: Session = Depends(get_db)):
    service = TransferOptimizerService(db)
    matrix = service.get_transfer_matrix()
    return {
        "total_transfer_partners": len(matrix),
        "transfer_partners": matrix
    }

@router.get("/convert", summary="Convert Card Points to Airline Miles / Hotel Points")
def convert_points(
    points: float = Query(10000.0, ge=0, le=100000000, description="Amount of credit card reward points to convert"),
    db: Session = Depends(get_db)
):
    service = TransferOptimizerService(db)
    result = service.calculate_transfer(card_points=points)
    return result
