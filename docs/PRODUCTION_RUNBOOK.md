# CredIntel release candidate — operations runbook

## Scope and safeguards

Single-instance educational credit-card comparison and public-policy analysis service. Not an issuer, lending platform, credit decision system, or production-grade financial advice service. No personal statements, card numbers, CVVs, PAN, Aadhaar or bank credentials should be uploaded. Catalogue entries and calculations are illustrative, not independently verified current issuer terms. The RBI market dataset has not yet been imported. No paid hosting service is created by this change.

## Configuration

Generate independent secrets locally, then store in your hosting provider's secret manager, never in the repository or a chat:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set `JWT_SECRET_KEY` to the first result and `RAG_ENCRYPTION_KEY` to the second. Set `PUBLIC_ORIGIN` to the exact HTTPS origin (no trailing slash), `ENVIRONMENT=production`, `DATABASE_URL=sqlite:////var/lib/credintel/credit_cards.db` and `RAG_DATA_DIR=/var/lib/credintel/rag`. Gemini and Tavily keys are optional; leave blank for offline policy retrieval and catalogue. Configure provider-side spending quotas and rotate any formerly committed signing keys. Rotating the RAG key without migrating encrypted indexes makes existing policies unreadable; preserve keys securely with backup procedures.

## Deployment options

- Local staging: build and run with Docker. Test behind an HTTPS reverse proxy. The provided Compose file binds only to localhost; use a reverse proxy for HTTPS. Data is on a named volume.
- Render: the default render.yaml remains a free ephemeral demo. It does NOT provide persistent accounts. The separate render.production.yaml is an optional paid Blueprint with a persistent disk. Approve pricing yourself, configure the branch and exact origin, verify that UID 10001 can write the mounted directory, and check service logs. See https://render.com/docs/disks and https://render.com/docs/blueprint-spec.
- Do not scale beyond one process/instance with this SQLite and in-memory rate-limiting architecture. Reverse proxy addresses may share a rate bucket; configure a trusted gateway with per-client quotas before public scale. Application quotas reset on restart. Provider quotas are required for cost control.

## Release gate

1. Review the pull request and CI results; do not merge on a failed check.
2. Build from the tested lock file and run the container persistence test. The tests use synthetic fixtures and no live provider credentials.
3. Back up existing DB and encrypted index directory before upgrades. Existing pre-encryption policy excerpts are not served; re-upload policies instead. Existing login tokens are invalidated by the session-table upgrade.
4. Deploy to staging with TLS and persistent storage; verify sign-in, wallet after restart, policy upload / ask / delete and data export/deletion; check actual provider requests with deliberately public test policies. Validate mount permissions, resource use and environment secrets.
5. Verify current issuer policies and display provenance before claiming precise rates or recommendation eligibility. Add an email verification and password recovery flow before collecting real customer accounts. Review privacy terms, regulatory obligations and provider processing/retention terms for your jurisdiction.
6. Establish error/uptime monitoring and backup/restore drills. Keep the prior image/commit available for rollback. Do not roll back to an older code version against a changed DB without a compatibility check.
7. For public high-volume launch: managed DB, schema migration strategy, centralized rate limiting, account recovery, stronger file-parser isolation, load and external security testing, formal data verification.

## Backups and recovery

Stop writes (maintenance window), then make a consistent SQLite backup using SQLite's backup API and copy the encrypted RAG directory from the same paused data volume. Encrypt and store backups outside the service, restrict access and document a short retention period. Store encryption keys separately in a secret manager. Test recovery in an isolated volume before replacing production. Keep backup retention aligned with the policy/account deletion policy; deletion from the live service is not immediate deletion from older backups. Do not use a raw copy of an actively written WAL-mode database as a backup.

## Security / privacy

Signed guest and account sessions are isolated; account sessions can be revoked, and users can delete accounts and policies. Policy text and excerpts are encrypted with an independent Fernet key; generic policy metadata, account identifiers and password hashes are in the database, so use encrypted storage and restricted access. Policy access expires after 24 hours by default; cleanup runs at startup and hourly. Gemini is opt-in per policy request. Logs avoid policy content and tokens. No cloud API request is needed for offline retrieval. Existing repository history may contain legacy secrets or uploads: rotate keys and review/purge affected history separately if needed. Avoid advertising production compliance until independently reviewed.
