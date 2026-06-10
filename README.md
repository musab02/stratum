# Stratum

**AI-ready data lake cleansing for mid-market enterprises (100–2,000 employees).**

Production platform for a high-ticket data services firm — profile, cleanse, export, audit, bill, and scale.

## Platform capabilities

| Module | Status |
|--------|--------|
| **Data Readiness Score™** | 5-dimension scoring (Completeness, Consistency, Duplication, Standardization, AI-Readiness) |
| **Profiler** | Per-column issues, recommendations, grade A–F |
| **Cleanser** | Dedupe, type coercion, dates, snake_case — deterministic |
| **Exports** | Parquet, JSONL, RAG chunks |
| **Audit logs** | Immutable trail for every transformation |
| **Pipeline configs** | Versioned YAML per run (reproducible) |
| **Auth** | JWT users (admin + client roles) |
| **Stripe billing** | Checkout for setup + monthly retainer |
| **Admin dashboard** | Ops overview, audit log, templates |
| **Connectors** | Salesforce, HubSpot, Dynamics, SharePoint, Google Drive (credential-gated) |

## Service packages

| Tier | Sources | Setup | Monthly | Includes |
|------|---------|-------|---------|----------|
| **Starter** | 2 | $5,000 | — | One-time cleanse + readiness report |
| **Growth** | 5 | $12,000 | $3,500 | Monthly monitoring + drift detection |
| **Enterprise** | Unlimited | $20,000 | $6,500 | Custom connectors + dedicated support |

Deliverables templates: `templates/` (proposals, SOWs, onboarding, playbooks, monthly reports).

## Quick start

```bash
./start.sh
```

Open the URL printed in the terminal.

- **Landing:** `/`
- **Client portal:** `/portal`
- **Admin:** `/admin` (default `admin@stratum.local` / `stratum-admin-change-me`)

## CLI

```bash
python -m stratum profile demo/messy_crm_export.csv
python -m stratum clean demo/messy_crm_export.csv -o ./output
python -m stratum demo
```

## API highlights

```
POST /api/auth/login
POST /api/pipelines/run          # upload + cleanse + audit
GET  /api/pipelines/{id}/audit
GET  /api/pipelines/{id}/download/config
GET  /api/packages
POST /api/billing/checkout
GET  /api/connectors/
POST /api/connectors/sync
GET  /api/admin/stats            # admin only
GET  /api/templates/{name}       # proposal, SOW, playbook templates
```

## Environment

| Variable | Default | Description |
|----------|---------|-------------|
| `STRATUM_HOST` | `127.0.0.1` | Bind address |
| `STRATUM_PORT` | auto 8090–8110 | Listen port |
| `STRATUM_DATA_DIR` | `./data` | Uploads, outputs, SQLite |
| `STRATUM_JWT_SECRET` | dev secret | **Change in production** |
| `STRATUM_ADMIN_EMAIL` | `admin@stratum.local` | Bootstrap admin |
| `STRATUM_ADMIN_PASSWORD` | `stratum-admin-change-me` | Bootstrap password |
| `STRIPE_SECRET_KEY` | — | Enables live billing (demo mode without) |
| `STRIPE_WEBHOOK_SECRET` | — | Stripe webhook verification |
| `STRATUM_PUBLIC_URL` | `http://127.0.0.1:8090` | Checkout redirect base |

Connector credentials: `SALESFORCE_CLIENT_ID`, `HUBSPOT_ACCESS_TOKEN`, `DYNAMICS_TENANT_ID`, `SHAREPOINT_CLIENT_ID`, `GOOGLE_DRIVE_CREDENTIALS_JSON`.

## Project layout

```
stratum/
  api/                 # FastAPI + routers (auth, admin, billing, connectors)
  stratum/             # Engine (profiler, cleanser, readiness, audit, config)
  web/                 # Landing, portal, admin UI
  templates/           # Proposals, SOWs, playbooks, reports
  demo/                # Sample messy CRM export
  tests/
```
