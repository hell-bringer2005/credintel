"""
Policy Upload & Analysis API (Fixed for raw PDF paste)
Handles PDF upload, raw PDF paste, text paste with proper decoding
"""

import os
import io
import re
import uuid
import hashlib
import zipfile
from starlette.concurrency import run_in_threadpool
from app.core.privacy import encrypt_text, decrypt_text
from app.services.policy_retention import cutoff
from app.core.config import settings
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Body
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from app.db.session import get_db
from app.models.user import UserUploadedDocument, FinePrintFinding, User
from app.core.policy_session import policy_owner
from app.services.gemini import gemini_service
from app.services.nutrient_pdf import nutrient_service
from app.services.policy_rag import policy_rag

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}


def _extract_text_from_upload(filename: str, content: bytes) -> tuple[str, List[Dict]]:
    """
    Extract text from uploaded file.
    Returns (full_text, pages).
    """
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    
    if ext == ".pdf":
        # Use Nutrient if available, else PyMuPDF
        pages = _extract_pages_from_pdf(content)
        full_text = "\n\n".join([p["text"] for p in pages])
        return full_text, pages
    elif ext == ".docx":
        pages = _extract_pages_from_docx(content)
        full_text = "\n\n".join([p["text"] for p in pages])
        return full_text, pages
    elif ext == ".txt":
        text = content.decode("utf-8", errors="ignore")
        pages = [{"page_number": 1, "text": text}]
        return text, pages
    else:
        raise HTTPException(status_code=415, detail=f"Unsupported file type '{ext}'")


def _extract_pages_from_pdf(content: bytes) -> List[Dict[str, Any]]:
    """Extract per-page text from PDF"""
    try:
        import pymupdf
        doc = pymupdf.open(stream=content, filetype="pdf")
        if len(doc) > 100 or doc.needs_pass:
            doc.close()
            raise HTTPException(status_code=422, detail="Use an unlocked PDF of at most 100 pages.")
        pages = []
        total_chars = 0
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            total_chars += len(text)
            if total_chars > 500000:
                doc.close()
                raise HTTPException(status_code=413, detail="Extracted text too large.")
            pages.append({"page_number": page_num + 1, "text": text})
        doc.close()
        return pages if pages else [{"page_number": 1, "text": ""}]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=422, detail="PDF could not be parsed.")


def _extract_pages_from_docx(content: bytes) -> List[Dict[str, Any]]:
    """Extract text from DOCX"""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > 1000 or sum(e.file_size for e in entries) > 30 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="Expanded DOCX is too large.")
            if "word/document.xml" not in archive.namelist():
                raise HTTPException(status_code=422, detail="Invalid DOCX.")
        from docx import Document
        doc = Document(io.BytesIO(content))
        full_text = "\n".join(para.text for para in doc.paragraphs)
        return [{"page_number": 1, "text": full_text}]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=422, detail="DOCX could not be parsed.")


def _is_raw_pdf_binary(text: str) -> bool:
    """Check if text contains raw PDF binary markers"""
    pdf_markers = ["%PDF-", "<</Linearized", "endobj", "endstream", "<</Type"]
    binary_count = sum(1 for marker in pdf_markers if marker in text[:500])
    return binary_count >= 2


@router.post("/upload", summary="Upload Credit Card Policy Document")
async def upload_policy_document(file: UploadFile = File(...), db: Session = Depends(get_db), owner: str = Depends(policy_owner)):
    """
    Accepts a credit card policy document in PDF, DOCX, or TXT format.
    """
    filename = os.path.basename((file.filename or "document").replace("\\", "/"))[:255]
    ext = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{ext}'. Accepted: .pdf, .docx, .txt"
        )

    content = await file.read(10 * 1024 * 1024 + 1)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Maximum upload size is 10 MB.")
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Extract text
    if ext == ".pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=415, detail="File is not a PDF.")
    return await run_in_threadpool(_process_policy, db, owner, filename, ext, content, file.content_type)


def _process_policy(db, owner, filename, ext, content, mime_type):
    if db.query(UserUploadedDocument).filter(UserUploadedDocument.user_id == owner, UserUploadedDocument.uploaded_at >= cutoff()).count() >= 10:
        raise HTTPException(status_code=429, detail="Maximum 10 active policies per account or session.")
    full_text, pages = _extract_text_from_upload(filename, content)
    
    if len(full_text) > 500000:
        raise HTTPException(status_code=413, detail="Extracted text exceeds 500,000 characters.")
    if not full_text.strip():
        raise HTTPException(status_code=422, detail="No readable text; scanned PDFs require OCR.")
    if db.get(User, owner) is None:
        db.add(User(id=owner, email=f"{owner}@guest.invalid", full_name="Guest session", password_hash="!"))
        db.flush()
    # Store in DB
    doc_obj = UserUploadedDocument(
        user_id=owner,
        file_name="policy" + ext,
        file_hash=hashlib.sha256(content).hexdigest(),
        storage_path="encrypted-rag-index",
        mime_type=mime_type or "application/octet-stream",
        status="COMPLETED"
    )
    db.add(doc_obj)
    db.flush()

    # Run analysis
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
            excerpt_text=encrypt_text(f["excerpt_text"])
        )
        db.add(ff)

    # Build a page-aware retrieval index for grounded Q&A.
    try:
        rag_stats = policy_rag.index_document(str(doc_obj.id), pages, filename)
    except Exception as e:
        raise HTTPException(status_code=422, detail="Policy indexing failed.")

    doc_id = str(doc_obj.id)
    try:
        db.commit()
    except Exception:
        db.rollback()
        policy_rag.delete_document(doc_id)
        raise
    return {
        "document_id": doc_id,
        "file_name": filename,
        "pages_extracted": len(pages),
        "characters_extracted": len(full_text),
        "status": "PROCESSED",
        "fine_print_findings_count": len(findings),
        "findings": findings,
        "rag": rag_stats,
    }


@router.post("/analyze-with-gemini", summary="Analyze policy with Gemini AI")
async def analyze_with_gemini(
    document_id: str = Body(...),
    card_name: str = Body(default="Unknown Card", max_length=150),
    cloud_ai: bool = Body(default=False),
    db: Session = Depends(get_db),
    owner: str = Depends(policy_owner),
):
    """
    Analyze uploaded document with Gemini AI.
    """
    doc = db.query(UserUploadedDocument).filter_by(id=document_id, user_id=owner).filter(UserUploadedDocument.uploaded_at >= cutoff()).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    if not cloud_ai:
        raise HTTPException(status_code=400, detail="Explicit cloud AI consent required.")
    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured.")

    findings = db.query(FinePrintFinding).filter_by(document_id=doc.id).all()
    
    # Build context from indexed source passages, with findings as fallback
    context_parts = []
    for f in findings:
        part = f"[{f.severity}] {f.title}\n"
        part += f"Category: {f.finding_category}\n"
        part += f"Details: {f.explanation}\n"
        if f.amount_or_rate:
            part += f"Amount/Rate: {f.amount_or_rate}\n"
        if f.excerpt_text:
            part += f"Exact Text: {decrypt_text(f.excerpt_text) or 'Unavailable'}\n"
        context_parts.append(part)
    
    full_context = policy_rag.get_document_text(str(doc.id)) or "\n\n".join(context_parts)

    analysis = await run_in_threadpool(gemini_service.analyze_policy_pdf, full_context, card_name)

    return {
        "document_id": document_id,
        "card_name": card_name,
        "gemini_analysis": analysis,
        "context_length": len(full_context),
    }


@router.post("/pros-cons", summary="Generate AI pros/cons")
def generate_pros_cons(card_data: Dict[str, Any] = Body(...)):
    """Generate AI pros/cons for a card"""
    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured.")
    
    result = gemini_service.generate_pros_cons(card_data)
    
    # Add manual data if available
    from app.services.card_pros_cons import get_card_pros_cons
    slug = card_data.get("slug", "")
    manual = get_card_pros_cons(slug, card_data)
    if manual and not result.get("pros"):
        result = manual
    
    return result


@router.post("/ask", summary="Ask a question about uploaded policy")
def ask_question(
    document_id: str = Body(...),
    question: str = Body(..., min_length=3, max_length=2000),
    cloud_ai: bool = Body(default=False),
    db: Session = Depends(get_db),
    owner: str = Depends(policy_owner),
):
    """Grounded Q&A"""
    doc = db.query(UserUploadedDocument).filter_by(id=document_id, user_id=owner).filter(UserUploadedDocument.uploaded_at >= cutoff()).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    if not policy_rag.get_stats(str(document_id)).get("indexed"):
        raise HTTPException(status_code=410, detail="Policy index unavailable. Upload the policy again.")
    retrieved = policy_rag.retrieve(str(document_id), question, top_k=6)
    if not retrieved:
        return {
            "answer": "I couldn't find enough relevant text in the uploaded policy to verify that.",
            "confidence": 0.0,
            "citations": [],
            "retrieved_chunks": 0,
        }

    context_parts = []
    for item in retrieved:
        context_parts.append(
            f"SOURCE: {item['file_name']} | PAGE: {item['page_number']} | RELEVANCE: {item['relevance']}\n{item['text']}"
        )
    context = "\n\n---\n\n".join(context_parts)

    result = gemini_service.answer_question(question, context) if cloud_ai and gemini_service.available else {}
    if not result.get("answer") or result.get("confidence") == 0:
        result = {
            "answer": "Here are the most relevant passages from your policy. AI generation is unavailable or not enabled for this request.",
            "confidence": None,
            "answer_mode": "retrieval_only",
        }
    result["citations"] = [
        {
            "page_number": item["page_number"],
            "file_name": item["file_name"],
            "text_span": item["text"][:500],
            "relevance": item["relevance"],
        }
        for item in retrieved
    ]
    result["retrieved_chunks"] = len(retrieved)
    result["rag"] = True
    return result


@router.get("/{document_id}/rag-status", summary="Get policy RAG status")
def rag_status(document_id: str, db: Session = Depends(get_db), owner: str = Depends(policy_owner)):
    doc = db.query(UserUploadedDocument).filter_by(id=document_id, user_id=owner).filter(UserUploadedDocument.uploaded_at >= cutoff()).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"document_id": document_id, **policy_rag.get_stats(str(document_id))}


@router.get("/{document_id}/findings", summary="Get findings")
def get_findings(document_id: str, db: Session = Depends(get_db), owner: str = Depends(policy_owner)):
    doc = db.query(UserUploadedDocument).filter_by(id=document_id, user_id=owner).filter(UserUploadedDocument.uploaded_at >= cutoff()).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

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
                "excerpt_text": decrypt_text(f.excerpt_text),
            }
            for f in findings
        ]
    }


@router.post("/analyze-text", summary="Analyze pasted text (handles raw PDF)")
async def analyze_text_directly(
    text: str = Body(..., min_length=10, max_length=200000),
    card_name: str = Body(default="Unknown Card", max_length=150),
    cloud_ai: bool = Body(default=False),
    db: Session = Depends(get_db),
    owner: str = Depends(policy_owner),
):
    """
    Analyze pasted text directly. Handles:
    - Plain text (MITC, T&C paragraphs)
    - Raw PDF binary paste (extracts readable parts)
    """
    cleaned_text = text.strip()
    if _is_raw_pdf_binary(cleaned_text):
        raise HTTPException(status_code=422, detail="Upload the original PDF instead.")
    if not cleaned_text or len(cleaned_text) > 200000:
        raise HTTPException(status_code=422, detail="Paste readable text of at most 200,000 characters.")
    from starlette.datastructures import UploadFile as StarletteUploadFile
    upload = StarletteUploadFile(file=io.BytesIO(cleaned_text.encode("utf-8")), filename="pasted-policy.txt")
    result = await upload_policy_document(file=upload, db=db, owner=owner)
    result["text_length"] = len(cleaned_text)
    result["gemini_analysis"] = await run_in_threadpool(gemini_service.analyze_policy_pdf, cleaned_text, card_name) if cloud_ai and gemini_service.available else None
    return result


@router.delete("/{document_id}", summary="Delete owned policy and retrieval index")
def delete_policy(document_id: str, db: Session = Depends(get_db), owner: str = Depends(policy_owner)):
    doc = db.query(UserUploadedDocument).filter_by(id=document_id, user_id=owner).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    policy_rag.delete_document(str(doc.id))
    db.delete(doc)
    db.commit()
    return {"deleted": True}

@router.get("/", summary="List active policies in this account or guest session")
def list_policies(db: Session = Depends(get_db), owner: str = Depends(policy_owner)):
    rows = db.query(UserUploadedDocument).filter(UserUploadedDocument.user_id == owner, UserUploadedDocument.uploaded_at >= cutoff()).order_by(UserUploadedDocument.uploaded_at.desc()).limit(10).all()
    return {"documents": [{"document_id": r.id, "file_name": policy_rag.get_stats(str(r.id)).get("file_name", r.file_name), "uploaded_at": r.uploaded_at.isoformat()} for r in rows], "retention_hours": settings.POLICY_RETENTION_HOURS}
