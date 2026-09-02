"""
Policy Upload & Analysis API
Handles PDF/text upload, Gemini analysis, and structured findings storage
"""

import os
import io
import uuid
import hashlib
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from app.db.session import get_db
from app.models.user import UserUploadedDocument, FinePrintFinding
from app.services.gemini import gemini_service

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}
ALLOWED_MIMES = {
    "application/pdf",
    "text/plain",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "application/octet-stream",
}


def _extract_pages_from_pdf(content: bytes) -> List[Dict[str, Any]]:
    """Extract per-page text from a PDF file using PyMuPDF."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=content, filetype="pdf")
        pages = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            pages.append({"page_number": page_num + 1, "text": text})
        doc.close()
        return pages if pages else [{"page_number": 1, "text": ""}]
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"PDF parsing failed: {str(e)}")


def _extract_pages_from_docx(content: bytes) -> List[Dict[str, Any]]:
    """Extract text from a DOCX file."""
    try:
        from docx import Document
        doc = Document(io.BytesIO(content))
        full_text = "\n".join(para.text for para in doc.paragraphs)
        chunk_size = 1500
        chunks = [full_text[i:i + chunk_size] for i in range(0, max(len(full_text), 1), chunk_size)]
        return [{"page_number": i + 1, "text": chunk} for i, chunk in enumerate(chunks)]
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"DOCX parsing failed: {str(e)}")


def _extract_pages_from_txt(content: bytes) -> List[Dict[str, Any]]:
    """Decode a plain-text file."""
    try:
        text = content.decode("utf-8", errors="ignore")
        chunk_size = 1500
        chunks = [text[i:i + chunk_size] for i in range(0, max(len(text), 1), chunk_size)]
        return [{"page_number": i + 1, "text": chunk} for i, chunk in enumerate(chunks)]
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Text parsing failed: {str(e)}")


def _parse_upload(filename: str, content: bytes) -> List[Dict[str, Any]]:
    """Route to correct parser based on file extension."""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext == ".pdf":
        return _extract_pages_from_pdf(content)
    elif ext == ".docx":
        return _extract_pages_from_docx(content)
    elif ext == ".txt":
        return _extract_pages_from_txt(content)
    else:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{ext}'. Please upload a .pdf, .docx, or .txt file."
        )


@router.post("/upload", summary="Upload Credit Card Policy Document (PDF / DOCX / TXT)")
async def upload_policy_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Accepts a credit card policy document in PDF, DOCX, or TXT format.
    Extracts text page-by-page, runs fine-print pattern detection, persists findings.
    """
    filename = file.filename or "document"
    ext = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{ext}'. Accepted formats: .pdf, .docx, .txt"
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Extract pages
    pages = _parse_upload(filename, content)

    # Total chars extracted for confirmation
    total_chars = sum(len(p["text"]) for p in pages)

    # Store upload record
    doc_obj = UserUploadedDocument(
        user_id="default_user_sandbox",
        file_name=filename,
        file_hash=str(hash(content)),
        storage_path=f"/sandbox/uploads/{filename}",
        mime_type=file.content_type or "application/octet-stream",
        status="COMPLETED"
    )
    db.add(doc_obj)
    db.flush()

    # Run fine-print analysis
    from app.services.policy_analyzer import PolicyAnalyzerService
    analyzer = PolicyAnalyzerService()
    findings = analyzer.analyze_document_pages(pages)
    for f in findings:
        ff = FinePrintFinding(
            document_id=doc_obj.id,
            finding_category=f["category"],
            severity=f["severity"],
            title=f["title"],
            explanation=f["explanation"],
            amount_or_rate=f["amount_or_rate"],
            page_number=f["page_number"],
            section_title=f["section_title"],
            excerpt_text=f["excerpt_text"]
        )
        db.add(ff)

    db.commit()

    return {
        "document_id": doc_obj.id,
        "file_name": filename,
        "file_type": ext.lstrip(".").upper(),
        "pages_extracted": len(pages),
        "characters_extracted": total_chars,
        "status": "PROCESSED",
        "fine_print_findings_count": len(findings),
        "findings": findings
    }


@router.post("/analyze-with-gemini", summary="Analyze policy with Gemini AI")
async def analyze_with_gemini(
    document_id: str = Body(...),
    card_name: str = Body(default="Unknown Card"),
    db: Session = Depends(get_db)
):
    """
    Re-analyze an uploaded document with Gemini AI for deeper insights.
    """
    doc = db.query(UserUploadedDocument).filter_by(id=document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured. Set GEMINI_API_KEY in .env")

    # Reconstruct full text from findings (or re-parse if needed)
    findings = db.query(FinePrintFinding).filter_by(document_id=doc.id).all()
    full_text = "\n\n".join([
        f.title + " " + f.explanation + " " + (f.excerpt_text or "")
        for f in findings
    ])

    # Call Gemini for deep analysis
    analysis = gemini_service.analyze_policy_pdf(full_text, card_name)

    return {
        "document_id": document_id,
        "card_name": card_name,
        "gemini_analysis": analysis,
        "analyzed_at": "2026-09-02T00:00:00"
    }


@router.post("/pros-cons", summary="Generate AI pros/cons for a card")
def generate_pros_cons(
    card_data: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    """
    Use Gemini to generate human-readable pros/cons for a card.
    """
    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured.")

    result = gemini_service.generate_pros_cons(card_data)
    return result


@router.post("/ask", summary="Ask a question about uploaded policy")
def ask_question(
    document_id: str = Body(...),
    question: str = Body(...),
    db: Session = Depends(get_db)
):
    """
    Grounded Q&A using Gemini AI.
    """
    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured.")

    doc = db.query(UserUploadedDocument).filter_by(id=document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    findings = db.query(FinePrintFinding).filter_by(document_id=doc.id).all()
    context = "\n\n".join([
        f.title + " " + f.explanation + " " + (f.excerpt_text or "")
        for f in findings
    ])

    result = gemini_service.answer_question(question, context)
    return result


@router.post("/compare", summary="Compare Two Policy Documents")
def compare_policies(
    doc1_id: str = Body(...),
    doc2_id: str = Body(...),
    db: Session = Depends(get_db)
):
    """Compare two policy documents and extract high-impact diffs."""
    doc1 = db.query(UserUploadedDocument).filter_by(id=doc1_id).first()
    doc2 = db.query(UserUploadedDocument).filter_by(id=doc2_id).first()

    if not doc1 or not doc2:
        raise HTTPException(status_code=404, detail="One or both documents not found.")

    f1 = db.query(FinePrintFinding).filter_by(document_id=doc1.id).all()
    f2 = db.query(FinePrintFinding).filter_by(document_id=doc2.id).all()

    p1 = [{"page_number": f.page_number or 1, "text": f"{f.title} {f.explanation} {f.excerpt_text}"} for f in f1]
    p2 = [{"page_number": f.page_number or 1, "text": f"{f.title} {f.explanation} {f.excerpt_text}"} for f in f2]

    from app.services.policy_analyzer import PolicyAnalyzerService
    analyzer = PolicyAnalyzerService()
    diff = analyzer.compare_two_documents(p1, p2)

    return {
        "doc1_name": doc1.file_name,
        "doc2_name": doc2.file_name,
        "comparison_result": diff
    }


@router.get("/{document_id}/findings", summary="Get Extracted Fine Print & Hidden Charges")
def get_fine_print_findings(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(UserUploadedDocument).filter_by(id=document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found.")

    findings = db.query(FinePrintFinding).filter_by(document_id=doc.id).all()
    return {
        "document_id": doc.id,
        "file_name": doc.file_name,
        "total_findings": len(findings),
        "findings": [
            {
                "id": f.id,
                "category": f.finding_category,
                "severity": f.severity,
                "title": f.title,
                "explanation": f.explanation,
                "amount_or_rate": f.amount_or_rate,
                "page_number": f.page_number,
                "section_title": f.section_title,
                "excerpt_text": f.excerpt_text
            }
            for f in findings
        ]
    }
