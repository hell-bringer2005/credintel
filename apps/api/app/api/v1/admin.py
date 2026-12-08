from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.data_quality import DataQualityAuditor

router = APIRouter()

@router.get("/data-quality", summary="Run Data Quality Audit & Generate Integrity Score")
def get_data_quality_report(db: Session = Depends(get_db)):
    auditor = DataQualityAuditor(db)
    result = auditor.audit_all()
    return {**result, "notice": "Public catalogue integrity checks, not verification of current issuer terms."}
