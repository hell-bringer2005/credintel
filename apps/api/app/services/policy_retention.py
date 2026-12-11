"""Policy retention and deletion for single-instance deployment."""
from datetime import datetime, timedelta, timezone
from app.core.config import settings
from app.db.session import SessionLocal
from app.models.user import User, UserUploadedDocument, AuthSession
from app.services.policy_rag import policy_rag

def cutoff():
    return datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=settings.POLICY_RETENTION_HOURS)

def purge_expired():
    with SessionLocal() as db:
        db.query(AuthSession).filter(AuthSession.expires_at <= datetime.now(timezone.utc).replace(tzinfo=None)).delete(synchronize_session=False)
        rows = db.query(UserUploadedDocument).filter(UserUploadedDocument.uploaded_at < cutoff()).all()
        for row in rows:
            policy_rag.delete_document(str(row.id))
            db.delete(row)
        db.flush()
        guests = db.query(User).filter(User.email.endswith("@guest.invalid"), User.created_at < cutoff(), ~User.uploaded_documents.any()).all()
        for guest in guests:
            db.delete(guest)
        db.commit()
        return len(rows)
