from fastapi.testclient import TestClient
from app.main import app
from app.models.card import Card
from app.services.cardadvisor_loader import CardAdvisorLoader

def test_guest_documents_are_isolated(client):
    r = client.post("/api/v1/policies/analyze-text", json={"text": "Rent transactions earn no reward points.", "card_name": "Test"})
    assert r.status_code == 200, r.text
    doc_id = r.json()["document_id"]
    with TestClient(app) as other:
        assert other.get(f"/api/v1/policies/{doc_id}/findings").status_code == 404
        assert other.post("/api/v1/policies/ask", json={"document_id": doc_id, "question": "rent rewards"}).status_code == 404
    assert client.get(f"/api/v1/policies/{doc_id}/findings").status_code == 200

def test_register_login(client):
    payload = {"email": "test@example.com", "password": "long-test-password", "full_name": "Test User"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 200
    login = client.post("/api/v1/auth/login", json={k: payload[k] for k in ("email", "password")})
    assert login.status_code == 200
    assert login.json()["access_token"]
    assert client.post("/api/v1/auth/login", json={"email": payload["email"], "password": "wrong"}).status_code == 401

def test_reward_exclusions_and_negative_spending(client):
    payload = {"card_slug": "hdfc-infinia-metal", "monthly_spending": {"RENT": 10000, "GENERAL": 20000}}
    r = client.post("/api/v1/rewards/calculate", json=payload)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["category_breakdown"]["RENT"]["points_earned"] == 0
    assert data["annual_reward_monetary_value_inr"] == 7992
    assert client.post("/api/v1/rewards/calculate", json={**payload, "monthly_spending": {"GENERAL": -1}}).status_code == 422

def test_transfers_convert_actual_amount(client):
    r = client.get("/api/v1/transfers/convert?points=10000")
    assert r.status_code == 200
    rows = r.json()["top_value_redemption_options"]
    assert rows
    assert all(x["converted_partner_points"] == int(10000 / x["ratio_source"] * x["ratio_dest"]) for x in rows)
    assert client.get("/api/v1/transfers/convert?points=1").json()["top_value_redemption_options"] == []

def test_imported_rules_are_not_fabricated(db):
    CardAdvisorLoader().ingest_csv(db)
    card = db.query(Card).filter_by(slug="amex-centurion").one()
    rp = next(v for v in card.versions if v.is_current).reward_program
    assert rp.point_monetary_value_inr == 1
    assert len(rp.rules) == 1
    assert rp.rules[0].source.verification_status == "UNVERIFIED"
    assert rp.rules[0].source.source_type == "THIRD_PARTY_DATASET"


def test_account_wallet_isolated(client):
    first = {"email": "wallet1@example.com", "password": "test-wallet-password", "full_name": "First"}
    second = {**first, "email": "wallet2@example.com"}
    assert client.post("/api/v1/auth/register", json=first).status_code == 200
    assert client.put("/api/v1/auth/wallet", json={"card_slugs": ["hdfc-infinia-metal"]}).status_code == 200
    assert client.get("/api/v1/auth/wallet").json()["card_slugs"] == ["hdfc-infinia-metal"]
    with TestClient(app) as other:
        assert other.get("/api/v1/auth/wallet").status_code == 401
        assert other.post("/api/v1/auth/register", json=second).status_code == 200
        assert other.get("/api/v1/auth/wallet").json()["card_slugs"] == []
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/wallet").status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": first["email"], "password": first["password"]}).status_code == 200
    assert client.get("/api/v1/auth/wallet").json()["card_slugs"] == ["hdfc-infinia-metal"]
