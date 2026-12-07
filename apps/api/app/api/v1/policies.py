"""
Policy Upload & Analysis API (Fixed for raw PDF paste)
Handles PDF upload, raw PDF paste, text paste with proper decoding
"""

import os
import io
import re
import uuid
import hashlib
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Body
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from app.db.session import get_db
from app.models.user import UserUploadedDocument, FinePrintFinding
from app.services.gemini import gemini_service
from app.services.nutrient_pdf import nutrient_service
from app.services.tavily import tavily_service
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
        import fitz
        doc = fitz.open(stream=content, filetype="pdf")
        if len(doc) > 100 or doc.needs_pass:
            doc.close()
            raise HTTPException(status_code=422, detail="Use an unlocked PDF of at most 100 pages.")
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
    """Extract text from DOCX"""
    try:
        from docx import Document
        doc = Document(io.BytesIO(content))
        full_text = "\n".join(para.text for para in doc.paragraphs)
        return [{"page_number": 1, "text": full_text}]
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"DOCX parsing failed: {str(e)}")


def _is_raw_pdf_binary(text: str) -> bool:
    """Check if text contains raw PDF binary markers"""
    pdf_markers = ["%PDF-", "<</Linearized", "endobj", "endstream", "<</Type"]
    binary_count = sum(1 for marker in pdf_markers if marker in text[:500])
    return binary_count >= 2


def _clean_raw_pdf_text(text: str) -> str:
    """
    Attempt to extract readable text from raw PDF binary paste.
    PDFs contain text between 'BT' and 'ET' blocks or in streams.
    """
    # Try to extract readable text fragments
    readable_parts = []
    
    # Extract text in parentheses (common in PDF text objects)
    paren_texts = re.findall(r'\(([^)]+)\)', text)
    for t in paren_texts:
        if len(t) > 2 and t.isprintable() and not t.startswith('\\'):
            readable_parts.append(t.decode('latin-1') if isinstance(t, bytes) else t)
    
    # Try to extract stream content
    stream_pattern = rb'stream\s*(.*?)\s*endstream'
    streams = re.findall(stream_pattern, text.encode('latin-1'), re.DOTALL)
    for stream in streams:
        try:
            # Try zlib decompression
            import zlib
            decompressed = zlib.decompress(stream)
            # Extract text from decompressed stream
            text_fragments = re.findall(rb'[\x20-\x7E]{4,}', decompressed)
            for frag in text_fragments:
                readable_parts.append(frag.decode('ascii'))
        except:
            pass
    
    if readable_parts:
        return "\n".join(readable_parts[:100])  # Limit to avoid spam
    
    return ""


def _extract_text_from_pasted_content(content: str) -> str:
    """
    Handle pasted content that might be:
    1. Plain text (MITC, T&C copy-paste) - use as-is
    2. Raw PDF binary (%PDF-1.5...) - extract readable parts
    3. Hex-encoded PDF - decode first
    """
    if not content:
        return ""
    
    # Check for raw PDF binary
    if _is_raw_pdf_binary(content):
        cleaned = _clean_raw_pdf_text(content)
        if cleaned:
            return cleaned
        else:
            # Return a helpful message
            return "[Raw PDF detected - please use the Upload PDF button for proper text extraction]"
    
    # Regular text
    return content


@router.post("/upload", summary="Upload Credit Card Policy Document")
async def upload_policy_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Accepts a credit card policy document in PDF, DOCX, or TXT format.
    """
    filename = file.filename or "document"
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
    full_text, pages = _extract_text_from_upload(filename, content)
    
    # Store in DB
    doc_obj = UserUploadedDocument(
        user_id="default_user_sandbox",
        file_name=filename,
        file_hash=hashlib.sha256(content).hexdigest(),
        storage_path=f"/sandbox/uploads/{filename}",
        mime_type=file.content_type or "application/octet-stream",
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
            excerpt_text=f["excerpt_text"]
        )
        db.add(ff)

    # Build a page-aware retrieval index for grounded Q&A.
    try:
        rag_stats = policy_rag.index_document(str(doc_obj.id), pages, filename)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Policy indexing failed: {e}")

    db.commit()
    return {
        "document_id": doc_obj.id,
        "file_name": filename,
        "pages_extracted": len(pages),
        "characters_extracted": len(full_text),
        "status": "PROCESSED",
        "fine_print_findings_count": len(findings),
        "findings": findings,
        "full_text": full_text[:5000],  # Truncate for response
        "rag": rag_stats,
    }


@router.post("/analyze-with-gemini", summary="Analyze policy with Gemini AI")
async def analyze_with_gemini(
    document_id: str = Body(...),
    card_name: str = Body(default="Unknown Card"),
    db: Session = Depends(get_db)
):
    """
    Analyze uploaded document with Gemini AI.
    """
    doc = db.query(UserUploadedDocument).filter_by(id=document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured.")

    findings = db.query(FinePrintFinding).filter_by(document_id=doc.id).all()
    
    # Build context from findings
    context_parts = []
    for f in findings:
        part = f"[{f.severity}] {f.title}\n"
        part += f"Category: {f.finding_category}\n"
        part += f"Details: {f.explanation}\n"
        if f.amount_or_rate:
            part += f"Amount/Rate: {f.amount_or_rate}\n"
        if f.excerpt_text:
            part += f"Exact Text: {f.excerpt_text}\n"
        context_parts.append(part)
    
    full_context = "\n\n".join(context_parts)

    analysis = gemini_service.analyze_policy_pdf(full_context, card_name)

    # Enrich with Tavily data if available
    if tavily_service.available and card_name != "Unknown Card":
        tavily_data = tavily_service.search_card_info(card_name)
        if tavily_data.get("answer"):
            analysis["tavily_summary"] = tavily_data["answer"]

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
    db: Session = Depends(get_db)
):
    """Grounded Q&A"""
    doc = db.query(UserUploadedDocument).filter_by(id=document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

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

    result = gemini_service.answer_question(question, context) if gemini_service.available else {}
    if not result.get("answer") or result.get("confidence") == 0:
        result = {
            "answer": "Gemini is not configured, so here are the most relevant passages from your uploaded policy.",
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
def rag_status(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(UserUploadedDocument).filter_by(id=document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"document_id": document_id, **policy_rag.get_stats(str(document_id))}


@router.get("/{document_id}/findings", summary="Get findings")
def get_findings(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(UserUploadedDocument).filter_by(id=document_id).first()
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
            }
            for f in findings
        ]
    }


@router.post("/analyze-text", summary="Analyze pasted text (handles raw PDF)")
async def analyze_text_directly(
    text: str = Body(..., min_length=10),
    card_name: str = Body(default="Unknown Card"),
):
    """
    Analyze pasted text directly. Handles:
    - Plain text (MITC, T&C paragraphs)
    - Raw PDF binary paste (extracts readable parts)
    """
    if not gemini_service.available:
        raise HTTPException(status_code=503, detail="Gemini API not configured.")
    
    # Clean the text (handle raw PDF paste)
    cleaned_text = _extract_text_from_pasted_content(text)
    
    if not cleaned_text:
        raise HTTPException(status_code=400, detail="Could not extract readable text. Please paste plain text.")
    
    # Check if it's the "raw PDF detected" message
    if cleaned_text.startswith("[Raw PDF detected"):
        raise HTTPException(
            status_code=422,
            detail="Raw PDF binary detected. Please use 'Upload PDF' button or paste readable text only."
        )
    
    # Analyze with Gemini
    analysis = gemini_service.analyze_policy_pdf(cleaned_text, card_name)
    pros_cons = gemini_service.generate_pros_cons({"name": card_name, "raw_text": cleaned_text[:5000]})
    
    return {
        "gemini_analysis": analysis,
        "pros_cons": pros_cons,
        "text_length": len(cleaned_text),
        "was_cleaned": cleaned_text != text,
    }
