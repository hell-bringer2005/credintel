from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.core.guard import RequestGuard
from app.models.user import FinePrintFinding, UserUploadedDocument
from app.services.gemini import gemini_service

def test_policy_privacy_and_deletion(client, db, monkeypatch, tmp_path):
    import app.services.policy_rag as module
    monkeypatch.setattr(module, "RAG_ROOT", tmp_path)
    monkeypatch.setattr(gemini_service, "_available", True)
    def unexpected(*args, **kwargs):
        raise AssertionError("Cloud AI called without consent")
    monkeypatch.setattr(gemini_service, "analyze_policy_pdf", unexpected)
    monkeypatch.setattr(gemini_service, "answer_question", unexpected)
    text = "Rent transactions do not earn rewards. Annual fee is Rs 500."
    upload = client.post("/api/v1/policies/analyze-text", json={"text": text})
    assert upload.status_code == 200, upload.text
    doc_id = upload.json()["document_id"]
    assert text.encode() not in (tmp_path / f"{doc_id}.json").read_bytes()
    finding = db.query(FinePrintFinding).filter_by(document_id=doc_id).first()
    assert finding.excerpt_text.startswith("enc:v1:")
    assert "Rent transactions" not in finding.excerpt_text
    assert client.post("/api/v1/policies/analyze-with-gemini", json={"document_id": doc_id}).status_code == 400
    result = client.post("/api/v1/policies/ask", json={"document_id": doc_id, "question": "rent rewards"}).json()
    assert result["answer_mode"] == "retrieval_only"
    assert result["citations"]
    assert client.get("/api/v1/policies/").json()["documents"][0]["document_id"] == doc_id
    with TestClient(app) as other:
        assert other.delete(f"/api/v1/policies/{doc_id}").status_code == 404
    assert client.delete(f"/api/v1/policies/{doc_id}").status_code == 200
    assert not (tmp_path / f"{doc_id}.json").exists()
    assert client.get(f"/api/v1/policies/{doc_id}/findings").status_code == 404

def test_expired_policy_is_not_accessible(client, db):
    r = client.post("/api/v1/policies/analyze-text", json={"text": "Rent transactions do not earn rewards."})
    assert r.status_code == 200
    doc_id = r.json()["document_id"]
    row = db.get(UserUploadedDocument, doc_id)
    row.uploaded_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=8)
    db.commit()
    assert client.get(f"/api/v1/policies/{doc_id}/findings").status_code == 404

def test_file_and_body_limits(client):
    assert client.post("/api/v1/policies/upload", files={"file": ("fake.pdf", b"not a pdf", "application/pdf")}).status_code == 415
    assert client.post("/api/v1/policies/analyze-text", content=b"x" * (1024*1024+1), headers={"content-type":"application/json"}).status_code == 413

def test_production_headers_and_origin(client, monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "PUBLIC_ORIGIN", "https://credintel.example")
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert client.post("/api/v1/auth/logout", headers={"Origin":"https://other.example"}).status_code == 403
    with TestClient(app, base_url="https://credintel.example") as secure_client:
        r = secure_client.post("/api/v1/auth/register", json={"email":"secure@example.com","password":"secure-test-password","full_name":"Secure Test"},headers={"Origin":"https://credintel.example"})
        assert r.status_code == 200, r.text
        cookie = r.headers["set-cookie"].lower()
        assert "secure" in cookie and "httponly" in cookie and "samesite=strict" in cookie
        assert secure_client.get("/api/v1/auth/me").status_code == 200

def test_rate_limiter_is_bounded():
    guard = RequestGuard(None)
    assert guard.take("ip", 2, 60)
    assert guard.take("ip", 2, 60)
    assert not guard.take("ip", 2, 60)

def test_logout_revokes_bearer_and_delete_account(client):
    credentials = {"email":"delete@example.com","password":"delete-test-password","full_name":"Test"}
    token = client.post("/api/v1/auth/register", json=credentials).json()["access_token"]
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization":f"Bearer {token}"}).status_code == 401
    token2 = client.post("/api/v1/auth/login",json={"email":credentials["email"],"password":credentials["password"]}).json()["access_token"]
    assert client.request("DELETE","/api/v1/auth/me",json={"password":credentials["password"]}).status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization":f"Bearer {token2}"}).status_code == 401
