from app.models.card import Card, CardVersion
from app.models.bank import Bank
from app.models.reward import RewardRule

def test_seed_ingestion(db):
    banks = db.query(Bank).all()
    assert len(banks) >= 5, "Should have ingested at least 5 banks"
    
    cards = db.query(Card).all()
    assert len(cards) >= 4, "Should have ingested at least 4 credit cards"
    
    infinia = db.query(Card).filter_by(slug="hdfc-infinia-metal").first()
    assert infinia is not None
    assert infinia.bank.code == "HDFC"
    
    current_version = next((v for v in infinia.versions if v.is_current), None)
    assert current_version is not None
    assert current_version.annual_fee == 12500
    assert len(current_version.reward_program.rules) >= 2
    assert len(current_version.reward_exclusions) >= 1
