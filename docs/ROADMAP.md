# Execution Roadmap — Indian Credit Card Intelligence Platform

## Phase Overview

| Phase | Title | Key Deliverables | Status |
|-------|-------|------------------|--------|
| **Phase 0** | Architecture & Docs Setup | Project specification, Architecture, Database ERD, Roadmap, Data Sources spec | **[IN PROGRESS]** |
| **Phase 1** | Database & Core Foundation | PostgreSQL schema, Docker Compose, Seed Dataset, Kaggle Reference Dataset Ingestion, Data Quality Auditor | **[IN PROGRESS]** |
| **Phase 2** | Seed Data Ingestion & Quality | Normalization pipeline, Data Quality Report generation, zero critical error validation | `[PENDING]` |
| **Phase 3** | Card Master APIs | Card discovery, search, filtering, detail view with provenance, comparison matrix API | `[PENDING]` |
| **Phase 4** | Deterministic Reward Engine | Pure Python reward multiplier calculation, caps, MCC exclusions, net annual fee calculator | `[PENDING]` |
| **Phase 5** | Explainable Recommendation Engine | Rule-based recommendation engine with explicit "Why this card" & "Downsides" explanations | `[PENDING]` |
| **Phase 6** | User PDF Policy Upload | Secure MIME validation, isolated user document storage, PDF text extraction | `[PENDING]` |
| **Phase 7** | Structured Policy Extraction | Section detection, structured fee/reward/exclusion parser | `[PENDING]` |
| **Phase 8** | Fine-Print & Hidden Charge Intelligence | Hidden charge detector, severity scoring, easy-to-miss exclusions generator | `[PENDING]` |
| **Phase 9** | Policy RAG Q&A | Vector chunking (`pgvector`), grounded Q&A with page/section citations | `[PENDING]` |
| **Phase 10** | Two-Policy Comparison Engine | Diff engine comparing two uploaded PDF policies (Before vs After, Impact summary) | `[PENDING]` |
| **Phase 11** | User Portfolio Optimizer | Multi-card optimization, optimal card per spend category, incremental card value calculator | `[PENDING]` |
| **Phase 12** | Transfer Partner Graph Engine | Airline/Hotel point transfer graph, valuation calculator, redemption ratio visualizer | `[PENDING]` |
| **Phase 13** | Lounges, Offers, Milestones & Eligibility | Lounge finder with spend conditions, temporary offer tracker, milestone progress tracker | `[PENDING]` |
| **Phase 14** | Premium Frontend UI | Next.js 14 App Router, TypeScript, Tailwind CSS, Framer Motion interactive UI | `[PENDING]` |
| **Phase 15** | Admin Intelligence Dashboard | Data quality audit dashboard, policy change verification, unverified fact queue | `[PENDING]` |
| **Phase 16** | ML Personalization Experiments | Optional XGBoost / Logistic Regression card ranking vs rule-based engine benchmarking | `[PENDING]` |
| **Phase 17** | Security & Production Verification | Penetration test, PII protection, rate limiting, final integration verification report | `[PENDING]` |
