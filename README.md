# SSL Certificate Management Platform — Phase 1

Phase 1 starter for internal SSL inventory, public TLS inspection, expiry classification, and Excel/CSV import.

## Scope
- Domain inventory in PostgreSQL
- Excel (.xlsx/.xlsm) and CSV import
- Public TLS certificate scanner on port 443
- Expiry classification: VALID (>60 days), WARNING (31–60), NEED_RENEW (1–30), EXPIRED (<0)
- Dashboard summary and inventory table

## Important safety boundaries
- Renewal is disabled by default for imported domains.
- This phase does not call GoDaddy APIs or Azure write APIs.
- Scanner blocks DNS results that resolve to non-public IP addresses. This is an initial SSRF safeguard, not a substitute for production network egress controls.
- Use only domains you are authorized to inspect.
- Do not import private keys, PFX files, passwords, or API credentials.
- This starter has no authentication yet. Do not expose it publicly or use production data until authentication, TLS, authorization, and audit controls are implemented.

## CSV / Excel columns
Required: `hostname` (or `domain`).
Optional: `ssl_provider`, `dns_provider`, `hosting_provider`, `azure_app_service`, `environment`, `owner_team`, `renewal_enabled`.
Imported `renewal_enabled` is forced false for new records.

## Local development
1. Copy `.env.example` to `.env` and set a strong `POSTGRES_PASSWORD`.
2. Run `docker compose up --build`.
3. Open API docs at http://localhost:8000/docs.
4. Open dashboard at http://localhost:3000.
5. Import `templates/domain-inventory-template.csv`.

## API
- `GET /health`
- `POST /api/domains`
- `GET /api/domains`
- `GET /api/dashboard/summary`
- `POST /api/import`
- `POST /api/domains/{id}/scan`
- `POST /api/scan-all`

## Before production
Add authentication/RBAC, CSRF protections where applicable, strict CORS, rate limits, durable migrations (Alembic), scheduled scan worker, audit logging, backup/restore, DNS rebinding-resistant egress controls, and secure secret management. Validate GoDaddy and Azure API entitlements before enabling renewal/deployment.
