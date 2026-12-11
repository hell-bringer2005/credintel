from app.services.policy_rag import policy_rag
from app.services.gemini import gemini_service

def test_paste_and_retrieve_without_gemini(client, monkeypatch, tmp_path):
    import app.services.policy_rag as rag_module
    monkeypatch.setattr(rag_module, "RAG_ROOT", tmp_path)
    monkeypatch.setattr(gemini_service, "_available", False)
    response = client.post("/api/v1/policies/analyze-text", json={
        "text": "Rent transactions do not earn reward points. Annual fee is Rs 500.",
        "card_name": "Test card",
    })
    assert response.status_code == 200, response.text
    document_id = response.json()["document_id"]
    result = client.post("/api/v1/policies/ask", json={
        "document_id": document_id, "question": "rent reward points"
    })
    assert result.status_code == 200
    assert result.json()["citations"]
    assert result.json()["answer_mode"] == "retrieval_only"

def test_network_filter(client):
    result = client.get("/api/v1/cards?network=NOT_A_NETWORK")
    assert result.status_code == 200
    assert result.json()["total"] == 0
