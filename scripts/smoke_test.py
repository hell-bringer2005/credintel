"""Offline smoke test against the running app, using synthetic policy fixtures only."""
import httpx
import fitz

with httpx.Client(base_url="http://127.0.0.1:8000", timeout=45) as client:
    def check(method, path, **kwargs):
        response = client.request(method, path, **kwargs)
        response.raise_for_status()
        print(f"PASS {method} {path} [{response.status_code}]", flush=True)
        return response

    home = check("GET", "/")
    assert "text/html" in home.headers["content-type"]
    assert "assets/" in home.text
    assert check("GET", "/api/v1/health").json()["status"] == "ok"
    cards = check("GET", "/api/v1/cards").json()
    print("Catalogue count:", cards["total"], flush=True)
    assert cards["total"] >= 280
    slug = "hdfc-infinia-metal"
    check("GET", f"/api/v1/card-detail/{slug}/full")
    check("GET", "/api/v1/comparison", params=[("slugs", slug), ("slugs", "sbi-cashback-card")])
    profile = {"monthly_spending": {"GENERAL": 20000, "RENT": 10000}}
    result = check("POST", "/api/v1/rewards/calculate", json={"card_slug": slug, **profile}).json()
    assert result["annual_spending_total_inr"] == 360000
    check("POST", "/api/v1/recommendations", json=profile)
    check("POST", "/api/v1/portfolio/optimize", json={"existing_card_slugs": [slug], **profile})
    check("POST", "/api/v1/ml/rank", json=profile)
    for path in ["/api/v1/transfers", "/api/v1/transfers/convert", "/api/v1/lounges/", "/api/v1/milestones/", "/api/v1/offers/", "/api/v1/admin/data-quality", "/api/v1/gemini/status", "/api/v1/tavily/status"]:
        check("GET", path)
    with fitz.open() as pdf:
        pdf.new_page().insert_text((72,72), "Annual fee is Rs 500.")
        pdf.new_page().insert_text((72,72), "Rent transactions do not earn reward points.")
        data = pdf.tobytes()
    upload = check("POST", "/api/v1/policies/upload", files={"file": ("test-policy.pdf", data, "application/pdf")}).json()
    assert upload["pages_extracted"] == 2
    doc_id = upload["document_id"]
    answer = check("POST", "/api/v1/policies/ask", json={"document_id": doc_id, "question": "rent transactions reward points"}).json()
    assert any(c["page_number"] == 2 for c in answer["citations"])
    check("GET", f"/api/v1/policies/{doc_id}/rag-status")
    check("GET", f"/api/v1/policies/{doc_id}/findings")
    print("Full-stack HTTP smoke checks completed.", flush=True)
