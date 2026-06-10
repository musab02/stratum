# Stratum

**AI-ready data lake cleansing for mid-market enterprises (100–2,000 employees).**

Stratum is the product stack for a high-ticket data services firm:

1. **Setup engagement** ($5k–$20k) — inventory legacy sources, profile quality, cleanse schemas, export AI-ready artifacts.
2. **Monthly retainer** ($1.5k–$6.5k) — re-run pipelines, catch schema drift, keep internal AI tools accurate.

## What you get

| Layer | Purpose |
|-------|---------|
| **Profiler** | Quality score, null/duplicate analysis, per-column issues |
| **Cleanser** | Deduping, type coercion, date normalization, snake_case schemas |
| **Exporter** | Parquet, JSONL, and RAG chunk files for copilots and vector DBs |
| **Portal** | Upload messy exports, run pipelines, download artifacts |
| **CRM store** | Clients, engagements, pipeline history (SQLite) |

## Quick start

Requires **Python 3.11+** (3.13 recommended).

```bash
cd stratum
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run demo on sample messy CRM data
python -m stratum demo

# Start web app (landing + client portal)
./start.sh
# or: uvicorn api.app:app --reload --host 127.0.0.1 --port 8090
```

`./start.sh` prints the URL on startup. It auto-picks the first free port in **8090–8110** (8080 is often taken by other dev servers).

- **Landing:** `http://127.0.0.1:<port>/`
- **Client portal:** `http://127.0.0.1:<port>/portal`

## CLI

```bash
# Profile only
python -m stratum profile demo/messy_crm_export.csv

# Full cleanse + export
python -m stratum clean demo/messy_crm_export.csv -o ./output
```

## Pricing tiers (built into API)

| Tier | Setup | Monthly retainer |
|------|-------|------------------|
| Starter | $5,000 | $1,500 |
| Growth | $12,000 | $3,500 |
| Enterprise | $20,000 | $6,500 |

## Go-to-market playbook

**Ideal customer:** VP Ops, Head of Data, or IT director at a 100–2,000 employee company that bought Copilot/ChatGPT Enterprise or built an internal RAG bot — and it underperforms because the underlying data is a mess.

**First call:** Offer a free sample cleanse (portal upload). Walk through the quality score and recommendations live.

**Close:** Fixed-scope setup tied to 2–5 named sources. Retainer starts when the first production pipeline is scheduled.

**Deliverables per engagement:**

- Data source inventory + quality report
- Cleansed Parquet/JSONL/RAG exports
- Repeatable pipeline config (auditable, deterministic transforms)
- Monthly drift report on retainer

## Project layout

```
stratum/
  api/app.py          # FastAPI service
  stratum/            # Core engine
  web/                # Landing + portal
  demo/               # Sample messy CRM export
  data/               # Runtime uploads/output (created on first run)
```

## Environment

| Variable | Default | Description |
|----------|---------|-------------|
| `STRATUM_HOST` | `127.0.0.1` | Bind address for the web app |
| `STRATUM_PORT` | *(auto)* | Force a specific port; fails with a clear error if busy |
| `STRATUM_DATA_DIR` | `./data` | Uploads, outputs, SQLite DB |
