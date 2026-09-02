# System Architecture — Indian Credit Card Intelligence Platform

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Client Layer                              │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  React 18 + TypeScript + Vite + Tailwind CSS             │   │
│  │  ┌─────────┐ ┌────────────┐ ┌────────────┐ ┌──────────┐ │   │
│  │  │Explorer │ │ Comparison │ │ Calculator │ │ Analyzer │ │   │
│  │  └─────────┘ └────────────┘ └────────────┘ └──────────┘ │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP/REST
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        API Layer                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  FastAPI + Pydantic v2                                   │   │
│  │  ┌────────────────────────────────────────────────────┐  │   │
│  │  │  /api/v1/*  Route Modules                          │  │   │
│  │  │  ├── cards       → Card discovery & detail         │  │   │
│  │  │  ├── rewards     → Deterministic reward calculation │  │   │
│  │  │  ├── comparison  → Side-by-side card comparison    │  │   │
│  │  │  ├── policies    → PDF upload & fine-print analysis │  │   │
│  │  │  ├── recommendations → Explainable card ranking    │  │   │
│  │  │  ├── portfolio   → Multi-card spend optimization   │  │   │
│  │  │  ├── transfers   → Points transfer matrix          │  │   │
│  │  │  ├── admin       → Data quality audit              │  │   │
│  │  │  └── health      → System health check             │  │   │
│  │  └────────────────────────────────────────────────────┘  │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ SQLAlchemy ORM
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Service Layer                               │
│  ┌────────────────┐ ┌──────────────────┐ ┌──────────────────┐  │
│  │ Seed Ingestion │ │ Data Quality     │ │ Recommendation   │  │
│  │ Service        │ │ Auditor          │ │ Engine           │  │
│  └────────────────┘ └──────────────────┘ └──────────────────┘  │
│  ┌────────────────┐ ┌──────────────────┐ ┌──────────────────┐  │
│  │ Portfolio      │ │ Transfer         │ │ Policy Analyzer  │  │
│  │ Optimizer      │ │ Optimizer        │ │ Service          │  │
│  └────────────────┘ └──────────────────┘ └──────────────────┘  │
│  ┌────────────────┐                                             │
│  │ CardAdvisor    │                                             │
│  │ CSV Loader     │                                             │
│  └────────────────┘                                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data Layer                                  │
│  ┌──────────────────────┐  ┌─────────────────────────────────┐  │
│  │  SQLite (dev/local)  │  │  PostgreSQL + pgvector (prod)   │  │
│  │  credit_card_local.db│  │  credit_card_db                 │  │
│  └──────────────────────┘  └─────────────────────────────────┘  │
│  ┌──────────────────────┐                                        │
│  │  Redis (caching)     │                                        │
│  │  redis://localhost   │                                        │
│  └──────────────────────┘                                        │
└─────────────────────────────────────────────────────────────────┘
```

## 2. Component Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         FastAPI App                              │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                    main.py                               │    │
│  │  • CORS middleware                                       │    │
│  │  • Startup seed ingestion                                │    │
│  │  • Router registration                                   │    │
│  └─────────────────────────────────────────────────────────┘    │
│                              │                                   │
│         ┌────────────────────┼────────────────────┐             │
│         ▼                    ▼                    ▼             │
│  ┌────────────┐      ┌────────────┐      ┌────────────┐       │
│  │ api/v1/    │      │  services/ │      │  models/   │       │
│  │ routers    │─────▶│  business  │─────▶│  ORM       │       │
│  │            │      │  logic     │      │  entities  │       │
│  └────────────┘      └────────────┘      └────────────┘       │
│         │                    │                    │             │
│         │              ┌─────┴─────┐              │             │
│         │              │           │              │             │
│         ▼              ▼           ▼              ▼             │
│  ┌──────────┐   ┌──────────┐ ┌────────┐   ┌──────────┐       │
│  │ Pydantic │   │ Determ.  │ │ Policy │   │ SQLAlch. │       │
│  │ Schemas  │   │ Reward   │ │ Fine   │   │ Session  │       │
│  │          │   │ Engine   │ │ Print  │   │ & Engine │       │
│  └──────────┘   └──────────┘ └────────┘   └──────────┘       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## 3. Data Flow

### 3.1 Card Discovery Flow
```
User → GET /api/v1/cards → cards.py router → Card model query → JSON response
                                                        │
                                                        ▼
                                              Bank + Network joins
                                              Current version filter
```

### 3.2 Reward Calculation Flow
```
User → POST /api/v1/rewards/calculate → rewards.py router
                                            │
                                            ▼
                                    Load card + current_version
                                            │
                                            ▼
                                    Load reward_program + rules
                                            │
                                            ▼
                                    Load reward_exclusions (MCC set)
                                            │
                                            ▼
                                    For each spending category:
                                      • Check exclusion list
                                      • Find matching rule (or GENERAL fallback)
                                      • Calculate: (amount × rate) / 100
                                      • Apply cap if present
                                            │
                                            ▼
                                    Sum points → annual value
                                    Apply fee waiver logic
                                    Return net annual value
```

### 3.3 Policy Analysis Flow
```
User → POST /api/v1/policies/upload → policies.py router
                                          │
                                          ▼
                                  MIME validation (.pdf/.docx/.txt)
                                          │
                                          ▼
                                  Text extraction (PyMuPDF/python-docx)
                                          │
                                          ▼
                                  Page-by-page text map
                                          │
                                          ▼
                                  PolicyAnalyzerService.analyze_document_pages()
                                          │
                                          ▼
                                  Regex pattern matching (9 fine-print rules)
                                          │
                                          ▼
                                  Store findings + return structured results
```

### 3.4 Recommendation Flow
```
User → POST /api/v1/recommendations → recommendation_engine.py
                                          │
                                          ▼
                                  Load all active cards
                                          │
                                          ▼
                                  For each card:
                                    • Fee tolerance filter
                                    • Calculate monthly points per category
                                    • Apply caps & exclusions
                                    • Compute annual reward value
                                    • Check fee waiver eligibility
                                    • Add milestone bonus value
                                    • Compute net annual value
                                    • Generate explanations (why/downsides)
                                          │
                                          ▼
                                  Sort by net value → Top 5 results
```

## 4. Module Responsibilities

### 4.1 API Routers (`app/api/v1/`)

| Module | Endpoint | Purpose |
|--------|----------|---------|
| `health.py` | `GET /health` | System health & DB connectivity |
| `cards.py` | `GET /cards` | List/filter cards by bank, tier, network |
| `cards.py` | `GET /cards/{slug}` | Detailed card spec with provenance |
| `comparison.py` | `GET /comparison` | Side-by-side card comparison matrix |
| `rewards.py` | `POST /rewards/calculate` | Deterministic reward calculation |
| `recommendations.py` | `POST /recommendations` | Explainable card recommendations |
| `portfolio.py` | `POST /portfolio/optimize` | Multi-card spend routing optimization |
| `transfers.py` | `GET /transfers` | Transfer partner matrix |
| `transfers.py` | `GET /transfers/convert` | Points conversion calculator |
| `policies.py` | `POST /policies/upload` | PDF/DOCX/TXT policy upload & analysis |
| `policies.py` | `GET /policies/{id}/findings` | Retrieve fine-print findings |
| `policies.py` | `POST /policies/qa` | Grounded policy Q&A |
| `policies.py` | `POST /policies/compare` | Two-policy diff comparison |
| `admin.py` | `GET /admin/data-quality` | Data quality audit report |

### 4.2 Services (`app/services/`)

| Service | Responsibility |
|---------|----------------|
| `SeedIngestionService` | Parse `cards_seed.json` → normalized DB records with provenance |
| `CardAdvisorLoader` | Ingest `cardadvisor-india-credit-cards.csv` → 282 cards across 20+ issuers |
| `DataQualityAuditor` | Validate financial correctness, provenance completeness, anomaly detection |
| `RecommendationEngine` | Score cards against user spending patterns with explainable output |
| `PortfolioOptimizerService` | Calculate optimal category→card routing for multi-card portfolios |
| `TransferOptimizerService` | Model reward currency transfers to airline/hotel programs |
| `PolicyAnalyzerService` | Regex-based fine-print detection, grounded Q&A, policy comparison |
| `KaggleReferenceLoader` | Ingest Kaggle spending dataset for benchmark profiles |

### 4.3 Models (`app/models/`)

| Model | Purpose |
|-------|---------|
| `Bank` | Issuer information (HDFC, ICICI, SBI, etc.) |
| `CardNetwork` | Payment networks (Visa, Mastercard, RuPay, Amex, Diners) |
| `Card` | Master card entity with slug, tier, segment |
| `CardVersion` | Time-versioned card terms (fees, APR, forex) |
| `RewardProgram` | Reward currency definition |
| `RewardRule` | Category-specific reward rates with caps |
| `RewardExclusion` | MCC-based reward exclusions |
| `LoungeAccessRule` | Airport/railway lounge access conditions |
| `Milestone` | Spend-based bonus milestones |
| `Offer` | Temporary merchant offers |
| `TransferPartner` | Airline/hotel loyalty program transfer ratios |
| `Source` | Data provenance metadata |
| `SourceDocument` | Uploaded document references |
| `PolicyChangeEvent` | Card policy version diff tracking |
| `User` | User account information |
| `UserCard` | User's personal card collection |
| `UserUploadedDocument` | User-uploaded policy documents |
| `FinePrintFinding` | Extracted fine-print risks from documents |

## 5. Database Schema Overview

See `DATABASE.md` for full ERD and entity specifications.

Key design principles:
1. **Temporal Versioning**: `Card` → `CardVersion` allows point-in-time queries
2. **Data Provenance**: Every financial rule links to a `Source` record
3. **Normalized Structures**: Separate entities for banks, networks, rewards, benefits
4. **User Isolation**: User documents stored separately from master database

## 6. Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Backend Framework | FastAPI | Latest |
| ORM | SQLAlchemy | 2.x |
| Validation | Pydantic | v2 |
| Database (dev) | SQLite | 3.x |
| Database (prod) | PostgreSQL + pgvector | 16 |
| Cache | Redis | 7 |
| Migrations | Alembic | Latest |
| Frontend | React + TypeScript | 18.x |
| Build Tool | Vite | 5.x |
| Styling | Tailwind CSS | 3.x |
| Testing | pytest | Latest |
| Containerization | Docker Compose | 3.8 |

## 7. Deployment Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Railway (Production)                      │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Docker Container: credit_card_api                        │   │
│  │  • FastAPI app :8000                                      │   │
│  │  • Auto-seed on startup                                   │   │
│  │  • Health check endpoint                                  │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              │                                   │
│         ┌────────────────────┼────────────────────┐             │
│         ▼                    ▼                    ▼             │
│  ┌────────────┐      ┌────────────┐      ┌────────────┐       │
│  │ PostgreSQL │      │   Redis    │      │  Volume    │       │
│  │ + pgvector │      │   Cache    │      │  (uploads) │       │
│  └────────────┘      └────────────┘      └────────────┘       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## 8. Security Model

1. **Authentication**: JWT-based (HS256, 24h expiry)
2. **PII Isolation**: User documents in separate sandbox
3. **Document Validation**: MIME type checking, SHA256 dedup
4. **CORS**: Configurable origin whitelist
5. **Rate Limiting**: Planned (Phase 17)
6. **Encryption at Rest**: Planned for user documents

## 9. Data Provenance Model

Every financial fact in the master database carries:

```
Source {
  name: "HDFC Infinia Metal MITC Sep 2024"
  url: "https://www.hdfcbank.com/..."
  source_type: "OFFICIAL_DOCUMENT"
  verification_status: "HUMAN_VERIFIED" | "AI_EXTRACTED" | "UNVERIFIED"
  confidence_score: 1.0
  effective_date: "2024-09-01"
}
```

This ensures zero tolerance for hallucinated fees or unverified reward rates.

## 10. Performance Targets

| Metric | Target | Current |
|--------|--------|---------|
| Reward calculation | < 100ms | ~50ms |
| RAG Q&A response | < 2s | N/A (not implemented) |
| Card listing | < 200ms | ~80ms |
| Policy upload & analysis | < 5s | ~2s |
| Database queries | < 50ms | ~20ms |
