import os
import logging
import asyncio
from contextlib import suppress
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.core.guard import RequestGuard
from app.db.session import engine
from app.db.base import Base
from app.db.session import SessionLocal
from app.services.seed_ingestion import SeedIngestionService

from app.api.v1 import health, cards, comparison, rewards, admin, policies, recommendations, portfolio, transfers, lounges, ml_ranking, auth, card_detail, gemini_api, tavily_api

# Import the separate routers
from app.api.v1.lounges import lounges_router, milestones_router, offers_router

# Resolve the React build directory
WEB_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../web/dist"))
ASSETS_DIR = os.path.join(WEB_DIST, "assets")


def _do_seed():
    if os.getenv("TESTING") == "true":
        return
    db = SessionLocal()
    try:
        service = SeedIngestionService()
        counts = service.ingest_all(db)
        print(f"Startup Seed Ingestion Complete: {counts}")
        try:
            from app.services.cardadvisor_loader import CardAdvisorLoader
            csv_loader = CardAdvisorLoader()
            csv_counts = csv_loader.ingest_csv(db)
            print(f"CardAdvisor CSV Ingestion Complete: {csv_counts}")
        except FileNotFoundError:
            if settings.ENVIRONMENT == "production":
                raise
            print("CardAdvisor CSV not found — skipping CSV ingestion (place at data/reference/cardadvisor-india-credit-cards.csv)")
        except Exception as e:
            if settings.ENVIRONMENT == "production":
                raise
            print("CardAdvisor CSV ingestion failed")
    except Exception as e:
        if settings.ENVIRONMENT == "production":
            raise
        print("Startup seed ingestion failed")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _do_seed()
    from app.services.policy_retention import purge_expired
    if os.getenv('TESTING') != 'true':
        await asyncio.to_thread(purge_expired)
        async def retention_loop():
            while True:
                await asyncio.sleep(3600)
                try:
                    await asyncio.to_thread(purge_expired)
                except Exception:
                    logging.getLogger(__name__).exception('Policy retention cleanup failed')
        task = asyncio.create_task(retention_loop())
    else:
        task = None
    try:
        yield
    finally:
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


# Create tables if not exist
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
    docs_url=None if settings.ENVIRONMENT == "production" else "/docs",
    redoc_url=None if settings.ENVIRONMENT == "production" else "/redoc"
)

# Set CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.PUBLIC_ORIGIN] if settings.ENVIRONMENT == "production" else ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RequestGuard)

# Include Routers
app.include_router(health.router, prefix=settings.API_V1_STR, tags=["Health"])
app.include_router(cards.router, prefix=f"{settings.API_V1_STR}/cards", tags=["Cards"])
app.include_router(comparison.router, prefix=f"{settings.API_V1_STR}/comparison", tags=["Comparison"])
app.include_router(rewards.router, prefix=f"{settings.API_V1_STR}/rewards", tags=["Rewards"])
app.include_router(policies.router, prefix=f"{settings.API_V1_STR}/policies", tags=["Policies & Fine Print"])
app.include_router(recommendations.router, prefix=f"{settings.API_V1_STR}/recommendations", tags=["Recommendations"])
app.include_router(portfolio.router, prefix=f"{settings.API_V1_STR}/portfolio", tags=["Portfolio"])
app.include_router(transfers.router, prefix=f"{settings.API_V1_STR}/transfers", tags=["Points & Transfers"])
app.include_router(admin.router, prefix=f"{settings.API_V1_STR}/admin", tags=["Admin"])
app.include_router(lounges_router, prefix=f"{settings.API_V1_STR}/lounges", tags=["Lounges"])
app.include_router(milestones_router, prefix=f"{settings.API_V1_STR}/milestones", tags=["Milestones"])
app.include_router(offers_router, prefix=f"{settings.API_V1_STR}/offers", tags=["Offers"])
app.include_router(ml_ranking.router, prefix=f"{settings.API_V1_STR}/ml", tags=["ML Ranking"])
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Authentication"])
app.include_router(card_detail.router, prefix=f"{settings.API_V1_STR}/card-detail", tags=["Card Detail"])
app.include_router(gemini_api.router, prefix=f"{settings.API_V1_STR}/gemini", tags=["Gemini AI"])
app.include_router(tavily_api.router, prefix=f"{settings.API_V1_STR}/tavily", tags=["Tavily Search"])

# Mount static assets (JS, CSS, images) — must be before the SPA fallback
if os.path.isdir(ASSETS_DIR):
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")

@app.get("/", tags=["Root"])
def root():
    # In the single-service deployment the React build is served by FastAPI.
    web_index = os.path.join(WEB_DIST, "index.html")
    if os.path.exists(web_index):
        return FileResponse(web_index)
    return {
        "message": "Welcome to the Indian Credit Card Intelligence Platform API",
        "docs_url": "/docs",
        "health_check": f"{settings.API_V1_STR}/health"
    }


@app.get("/{path:path}", include_in_schema=False)
def spa_fallback(path: str):
    # Keep API routes above this catch-all; serve React routes from the same origin.
    if path.startswith("api/") or path.startswith("assets/"):
        raise HTTPException(status_code=404, detail="Not Found")
    web_index = os.path.join(WEB_DIST, "index.html")
    if os.path.exists(web_index):
        return FileResponse(web_index)
    raise HTTPException(status_code=404, detail="Not Found")
