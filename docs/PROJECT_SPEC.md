# Indian Credit Card Intelligence Platform — Project Specification

## 1. Product Overview
The **Indian Credit Card Intelligence Platform** is a production-grade fintech system engineered to help Indian consumers discover, compare, optimize, and decode their credit cards. Built on the core principle of **Financial Correctness over AI Creativity**, every financial statement, fee calculation, reward multiplier, and exclusion has explicit data provenance back to official bank disclosures (MITC, Cardmember Agreements, Fee Schedules).

---

## 2. Core Capabilities & Features

### 2.1 Public Master Credit Card Database
- **Issuers Covered**: HDFC Bank, ICICI Bank, Axis Bank, State Bank of India (SBI Card), American Express India, IDFC FIRST Bank, AU Small Finance Bank, IndusInd, Standard Chartered, Kotak Mahindra.
- **Card Networks**: Visa, Mastercard, RuPay (including UPI-credit card linkage), American Express, Diners Club.
- **Time-Versioned Card Specifications**: Historical tracking of card terms (`Card` → `CardVersion`). Allows point-in-time calculation ("What were the Infinia reward caps in August 2024 vs March 2025?").

### 2.2 Fine Print & Policy PDF Intelligence (User Sandbox)
- **Isolated User Storage**: User-uploaded PDFs (MITC, Terms & Conditions, Fee Tables) are stored securely in isolated user sandboxes and *never* overwrite the public master database.
- **Fine Print & Hidden Charge Extraction**:
  - Hidden surcharge detection (Rent, Wallet reloads, Education, Government, Utilities, Fuel surcharges, DCC markup).
  - Category capping & excluded Merchant Category Codes (MCCs).
  - Milestone qualification conditions & spending deadlines.
- **Evidence-Grounded RAG Q&A**: Every user question regarding uploaded documents provides page-level citations and exact text excerpts. Insufficient evidence triggers explicit fallback ("I couldn't verify that from the uploaded document.").

### 2.3 Deterministic Reward & Net Value Engine
- Pure Python/SQL deterministic calculation logic for:
  - Base vs Accelerated rewards.
  - Category-specific caps (per transaction, per billing cycle, per calendar month).
  - Milestone bonus calculations and net annual fee waiver threshold checks.
  - Net Annual Value (`Rewards + Milestone Vouchers + Lounge/Perk Value - Annual Fee - Applicable Surcharges`).

### 2.4 Lounge Finder & Spend Conditions
- Detailed Airport & Railway lounge access matrix for domestic and international terminals.
- Explicit tracking of minimum spend prerequisites (e.g. ₹35,000 spend in preceding quarter for ICICI/Axis lounge access).

### 2.5 Transfer Partner Graph Optimizer
- Graph-based reward currency transfer engine (Credit Card Points → Airline Frequent Flyer / Hotel Loyalty Programs).
- Tracks transfer ratios, minimum transfer increments, bonus transfer campaigns, and point valuations (INR per point).

### 2.6 Personal Portfolio & Spending Optimizer
- Analyzes user's multi-card portfolio to generate category-by-category spend routing ("Use Axis Atlas for Flights, HDFC Millennia for Amazon, Amex Platinum Travel for Utilities until ₹4L milestone").
- Calculates incremental annual value before recommending a new card acquisition.

### 2.7 Kaggle Reference Dataset Benchmarking
- Ingests public Kaggle reference datasets ("Credit Card Spending Habits in India") to construct customer spending profiles, benchmark category expense distributions (Bills, Food, Travel, Shopping, Entertainment), and stress-test recommendation engine algorithms.

---

## 3. Data Provenance & Verification Model
Each record in the master card database holds provenance metadata:
```json
{
  "source_name": "HDFC Bank Infinia Metal MITC Sep 2024",
  "source_url": "https://www.hdfcbank.com/content/api/contentstream-id/...",
  "source_type": "OFFICIAL_DOCUMENT",
  "page_number": 4,
  "section": "Fee & Charges Schedule",
  "verification_status": "HUMAN_VERIFIED",
  "confidence": 1.0,
  "effective_date": "2024-09-01"
}
```

---

## 4. Non-Functional Requirements
- **Security**: Strict PII isolation, JWT auth, document encryption at rest, MIME validation.
- **Performance**: Sub-100ms API response time for reward calculation endpoints; sub-2s RAG response latency.
- **Correctness**: Zero tolerance for hallucinated fees or invalid reward rates.
