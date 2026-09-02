# Data Sources & Provenance Policy — Indian Credit Card Intelligence Platform

## 1. Principles of Data Acquisition
1. **Public Data Only**: Data is sourced solely from publicly accessible bank disclosures (MITC, Schedule of Charges, Reward Policy PDFs, Official Bank Websites) and public open data reference sets (Kaggle Indian Credit Card Datasets, RBI payment statistics).
2. **Strict Provenance**: Every financial fact in the master database stores its lineage:
   - `source_name`
   - `source_url` / `document_id`
   - `source_type` (`OFFICIAL_DOCUMENT`, `BANK_WEBSITE`, `KAGGLE_REFERENCE`, `REGULATORY_FILING`)
   - `verification_status` (`UNVERIFIED`, `AI_EXTRACTED`, `HUMAN_VERIFIED`)
   - `confidence` (0.0 to 1.0)
   - `effective_date`
3. **No Blind Overwrites**: AI extractions do not write directly to `HUMAN_VERIFIED` production tables. They enter an `UNVERIFIED` state pending verification in the Admin Dashboard.

---

## 2. Kaggle Reference Dataset Integration
The platform integrates public Kaggle datasets (e.g. *Credit Card Spending Habits in India*, *Indian Credit Card Products Dataset*):
- **Purpose**:
  - Seed baseline customer transaction profiles (Bills, Food, Travel, Shopping, Entertainment, Rent).
  - Train & validate multi-card spend optimization algorithms.
  - Provide benchmark spending distributions for city-wise and tier-wise card recommendations.
- **Location**: `data/reference/kaggle_indian_credit_card_spending.csv`
- **Ingestion Script**: `apps/api/app/services/kaggle_reference_loader.py`

---

## 3. Human Verification Workflow
```
Public Document (PDF/Web) ──► Data Ingestion Pipeline ──► Extraction Normalizer
                                                                  │
                                                                  ▼
                                                      [ UNVERIFIED DB RECORD ]
                                                                  │
                                                        Admin Review Dashboard
                                                                  │
                                                                  ▼
                                                      [ HUMAN VERIFIED DB RECORD ]
```
