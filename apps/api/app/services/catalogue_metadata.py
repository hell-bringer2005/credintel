"""Read catalogue metadata without inventing missing eligibility or fees."""
from functools import lru_cache
from app.services.cardadvisor_loader import CardAdvisorLoader

@lru_cache(maxsize=1)
def catalogue_metadata():
    try:
        return {r["cardKey"]: r for r in CardAdvisorLoader().load_csv()}
    except FileNotFoundError:
        return {}
