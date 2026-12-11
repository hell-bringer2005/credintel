# CredIntel — Indian Credit Card Intelligence Platform

Full-stack AI-powered platform for analyzing Indian credit card policies, discovering hidden charges, and finding the best card for your spending pattern.

## Features

- **Card Explorer** — Browse 283 Indian credit cards across 21 banks
- **AI Policy Analyzer** — Upload PDF or paste text to extract hidden charges using Gemini AI
- **Live Offers** — Unverified web-search results via Tavily; expired local offers are excluded
- **Card Comparison** — Side-by-side comparison matrix
- **Reward Calculator** — Estimate base rewards using monthly spending; issuer transaction conditions are not fully modeled
- **Portfolio Optimizer** — Optimize your card portfolio for maximum value
- **My Wallet** — Guest or account-backed card selections and rule-based recommendations
- **Lounge Finder** — Search airport lounge access by city
- **Points Transfers** — Compare transfer partner values
- **Data Quality Audit** — Automated data quality scoring

## Tech Stack

- **Backend:** FastAPI + SQLAlchemy + SQLite (Python 3.13)
- **Frontend:** React + TypeScript + Vite + Tailwind CSS
- **AI:** Google Gemini 2.5 Flash (policy analysis, pros/cons)
- **Search:** Tavily API (live offers, card info)
- **PDF Processing:** PyMuPDF (up to 100 pages / 10 MB; text PDFs)

## Getting Started

### Prerequisites

- Python 3.13+
- Node.js 22+
- npm 10+

### Backend Setup

```bash
cd apps/api
python -m venv .venv
.venv/Scripts/activate  # Windows
pip install -c ../../requirements.lock.txt -r ../../requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend Setup

```bash
cd apps/web
npm install
npm run dev
```

### Environment Variables

Create `.env` in project root:

```env
# Gemini AI (free key from https://aistudio.google.com/app/apikey)
GEMINI_API_KEY=your_gemini_key
GEMINI_MODEL=gemini-2.5-flash

# Tavily Search (free key from https://tavily.com)
TAVILY_API_KEY=your_tavily_key

# Nutrient PDF (optional, from https://www.nutrient.io)
NUTRIENT_API_KEY=

# Generate and store a stable secret of at least 32 characters for production.
JWT_SECRET_KEY=
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/cards` | List all 283 cards |
| `GET /api/v1/card-detail/{slug}/full` | Full card detail + AI insights |
| `POST /api/v1/policies/upload` | Upload PDF for analysis |
| `POST /api/v1/policies/analyze-text` | Analyze pasted text |
| `GET /api/v1/tavily/offers?card_name=X` | Live offers from web |
| `POST /api/v1/policies/pros-cons` | AI-generated pros/cons |
| `GET /api/v1/lounges/` | Lounge access rules |
| `POST /api/v1/portfolio/optimize` | Portfolio optimization |

## Project Structure

```
apps/
├── api/                    # FastAPI backend
│   ├── app/
│   │   ├── api/v1/        # API routes
│   │   ├── core/          # Config, database
│   │   ├── models/        # SQLAlchemy models
│   │   ├── services/      # Gemini, Tavily, PDF services
│   │   └── main.py        # App entry point
│   ├── tests/             # Pytest tests
│   └── requirements.txt
├── web/                    # React frontend
│   └── src/
│       └── App.tsx        # Main UI component
└── data/reference/         # CardAdvisor CSV dataset
```

## License

MIT License

## Emergency deployment (free Render web service)

CredIntel can now be deployed as a **single Render Docker web service**: the React/Vite frontend is built into the same container and served by FastAPI, so no separate frontend host is required. Set `GEMINI_API_KEY` and optionally `TAVILY_API_KEY` in Render's environment variables. The app uses `/api/v1` on the same origin.

Free hosting caveats: Render free web services can spin down after 15 minutes of inactivity and have an ephemeral filesystem. Uploaded policy/RAG files are therefore demo/session data and should not be treated as permanent storage. See Render's current free-service documentation for limits.


## Verification and limitations

Run `PYTHONPATH=apps/api python -m pytest apps/api/tests -v` from the repository root, and `npm ci && npm run build` in `apps/web`. CI also starts a fresh application and checks HTTP routes and browser interactions.

Policy Q&A uses TF-IDF retrieval with optional, explicitly consented Gemini generation and offline citations. Guest and account documents are isolated; policy excerpts and RAG indexes are encrypted; policy access expires by default after 24 hours. Never upload personal records. JWT signing and RAG encryption keys are separate in production. Never commit either.

The imported CardAdvisor catalogue is third-party data, not independently verified bank terms. Unknown forex/APR fields are not assumed to be default rates. Recommendations, reward and portfolio calculations are illustrative base-rate estimates; accelerated categories, exact MCC/transaction rounding, taxes, fee waivers and issuer-specific eligibility require verified terms. ML ranking is a weighted heuristic, not a trained logistic or XGBoost model. RBI monthly data source and schema are documented in data/reference/RBI_DATASET.md; original RBI rows have not been imported.

## Production release candidate

See [the production operations runbook](docs/PRODUCTION_RUNBOOK.md) for deployment, environment keys, backups, privacy and release checks. The optional [persistent Render Blueprint](render.production.yaml) requires a paid plan; the default free service remains ephemeral. This is a single-instance educational release candidate, not an independently verified financial product. Use only after passing release gates and verifying your hosting configuration.
