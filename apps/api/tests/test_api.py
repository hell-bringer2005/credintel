def test_health_check_endpoint(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"] == "healthy"


def test_list_cards_endpoint(client):
    res = client.get("/api/v1/cards")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 4
    assert len(data["cards"]) >= 4


def test_get_card_detail_endpoint(client):
    res = client.get("/api/v1/cards/hdfc-infinia-metal")
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "HDFC Bank Infinia Credit Card Metal Edition"
    assert data["fees"]["annual_fee"] == 12500
    assert len(data["reward_program"]["rules"]) >= 2
    assert "provenance" in data["reward_program"]["rules"][0]


def test_compare_cards_endpoint(client):
    res = client.get("/api/v1/comparison?slugs=hdfc-infinia-metal&slugs=sbi-cashback-card")
    assert res.status_code == 200
    data = res.json()
    assert data["compared_cards_count"] == 2
    assert len(data["comparison"]) == 2


def test_recommendations_endpoint(client):
    payload = {
        "monthly_spending": {"TRAVEL": 40000, "DINING": 20000, "GENERAL": 20000},
        "monthly_income_inr": 150000,
        "annual_fee_tolerance_inr": 15000,
        "travel_frequency": "HIGH"
    }
    res = client.post("/api/v1/recommendations", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["total_recommendations"] >= 1
    assert "why_this_card" in data["recommendations"][0]


def test_portfolio_optimizer_endpoint(client):
    payload = {
        "existing_card_slugs": ["hdfc-infinia-metal", "sbi-cashback-card"],
        "monthly_spending": {"TRAVEL": 50000, "SHOPPING": 30000, "FOOD": 10000}
    }
    res = client.post("/api/v1/portfolio/optimize", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["total_portfolio_cards"] == 2
    assert "best_card_per_category" in data


def test_transfers_endpoint(client):
    res = client.get("/api/v1/transfers")
    assert res.status_code == 200
    data = res.json()
    assert data["total_transfer_partners"] >= 1


def test_policy_upload_and_findings_endpoint(client):
    policy_sample = """
    HDFC Bank Credit Card Member Agreement & MITC Terms
    Fee & Tariff Schedule 2024
    Joining fee: Rs 12500, Annual fee: Rs 12500.
    1% surcharge on rent transaction MCC 6513. No reward points on rent.
    Wallet load transactions incur 1% fee.
    Redemption fee of Rs 99 + GST applies on reward redemption.
    DCC fee of 1% on dynamic currency conversion.
    Lounge access requires quarterly spend of Rs 50000 in preceding quarter.
    """
    files = {"file": ("test_mitc.txt", policy_sample.encode("utf-8"), "text/plain")}
    res = client.post("/api/v1/policies/upload", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "PROCESSED"
    assert data["fine_print_findings_count"] >= 3
    doc_id = data["document_id"]

    # Test findings endpoint
    findings_res = client.get(f"/api/v1/policies/{doc_id}/findings")
    assert findings_res.status_code == 200
    findings_data = findings_res.json()
    assert findings_data["total_findings"] >= 3

