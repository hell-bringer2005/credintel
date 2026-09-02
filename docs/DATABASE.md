# Database Schema & Entity Design — Indian Credit Card Intelligence Platform

## 1. Data Model Principles
1. **Temporal Versioning**: Cards evolve over time (`Card` → `CardVersion`). Queries specify point-in-time rules (`transaction_date` vs `effective_from` / `effective_to`).
2. **Data Provenance**: Every financial rule entity references a `source_id` pointing to an authoritative document or web source.
3. **Normalized Structures**: Separate entities for banks, networks, cards, versions, reward programs, rules, MCC exclusions, lounge rules, transfer partners, and user portfolios.

---

## 2. Entity Relationship Overview

```mermaid
erDiagram
    BANK ||--o{ CARD : issues
    CARD_NETWORK ||--o{ CARD : operates
    CARD ||--o{ CARD_VERSION : has_versions
    CARD_VERSION ||--o{ REWARD_PROGRAM : defines
    REWARD_PROGRAM ||--o{ REWARD_RULE : contains
    REWARD_PROGRAM ||--o{ TRANSFER_PARTNER : connects
    CARD_VERSION ||--o{ REWARD_EXCLUSION : excludes
    CARD_VERSION ||--o{ MILESTONE : tracks
    CARD_VERSION ||--o{ LOUNGE_ACCESS_RULE : grants
    CARD_VERSION ||--o{ FEE_STRUCTURE : charges
    SOURCE ||--o{ SOURCE_DOCUMENT : contains
    SOURCE_DOCUMENT ||--o{ CARD_VERSION : verifies
    USER ||--o{ USER_CARD : owns
    USER ||--o{ USER_UPLOADED_DOCUMENT : uploads
    USER_UPLOADED_DOCUMENT ||--o{ FINE_PRINT_FINDING : yields
```

---

## 3. Schema Entities Specification

### 3.1 `banks`
- `id` (UUID, Primary Key)
- `name` (VARCHAR) e.g., "HDFC Bank"
- `code` (VARCHAR, Unique) e.g., "HDFC"
- `logo_url` (VARCHAR)
- `website_url` (VARCHAR)
- `created_at` (TIMESTAMP)

### 3.2 `card_networks`
- `id` (UUID, Primary Key)
- `name` (VARCHAR) e.g., "Visa", "Mastercard", "RuPay", "Amex"
- `code` (VARCHAR, Unique)

### 3.3 `cards`
- `id` (UUID, Primary Key)
- `bank_id` (UUID, FK to `banks`)
- `network_id` (UUID, FK to `card_networks`)
- `name` (VARCHAR) e.g., "Infinia Metal"
- `slug` (VARCHAR, Unique) e.g., "hdfc-infinia-metal"
- `tier` (VARCHAR) e.g., "ULTRA_PREMIUM", "PREMIUM", "ENTRY", "CO_BRANDED"
- `target_segment` (VARCHAR) e.g., "Travel, Lifestyle"
- `is_active` (BOOLEAN)

### 3.4 `card_versions`
- `id` (UUID, Primary Key)
- `card_id` (UUID, FK to `cards`)
- `version_name` (VARCHAR) e.g., "v2024.2"
- `effective_from` (DATE)
- `effective_to` (DATE, Nullable)
- `is_current` (BOOLEAN)
- `joining_fee` (NUMERIC)
- `annual_fee` (NUMERIC)
- `renewal_fee` (NUMERIC)
- `fee_waiver_spend_threshold` (NUMERIC, Nullable)
- `forex_markup_percent` (NUMERIC)
- `apr_percent` (NUMERIC)

### 3.5 `sources` & `source_documents`
- `sources`: `id`, `name`, `url`, `source_type`, `verification_status`, `confidence_score`.
- `source_documents`: `id`, `source_id`, `file_name`, `file_hash`, `mime_type`, `extracted_text`.

### 3.6 `reward_programs` & `reward_rules`
- `reward_programs`: `id`, `card_version_id`, `program_name`, `currency_name`, `point_monetary_value_inr`.
- `reward_rules`: `id`, `reward_program_id`, `rule_type`, `category`, `multiplier`, `point_rate_percent`, `min_tx_amount`, `max_tx_amount`, `cap_points`, `cap_period`, `channel`, `source_id`.

### 3.7 `reward_exclusions`
- `id`, `card_version_id`, `mcc_code`, `category_name`, `reason`, `source_id`.

### 3.8 `lounge_access_rules`
- `id`, `card_version_id`, `lounge_type`, `free_visits_per_quarter`, `free_visits_per_year`, `spend_condition_amount`, `spend_condition_period_days`, `source_id`.

### 3.9 `transfer_partners`
- `id`, `reward_program_id`, `partner_name`, `partner_type`, `ratio_source`, `ratio_dest`, `min_transfer_points`, `source_id`.

### 3.10 `users`, `user_uploaded_documents`, `fine_print_findings`
- User PDF document isolation and fine print risk extraction storage.
