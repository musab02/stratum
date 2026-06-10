# Stratum Service Delivery Playbook

## Standard workflow (every engagement)

1. **Intake** — Client uploads or connector syncs source data
2. **Profile** — Generate Data Readiness Score™ (5 dimensions)
3. **Configure** — Save pipeline YAML with cleansing options
4. **Cleanse** — Run deterministic transforms; log every step to audit trail
5. **Export** — Parquet + JSONL + RAG chunks
6. **Report** — Deliver readiness report and recommendations
7. **Handoff** — Client downloads artifacts; config stored for re-runs

## Tier-specific

### Starter
- Max 2 sources, one-time only
- No drift monitoring

### Growth
- Max 5 sources
- Monthly re-run; compare against previous pipeline for drift
- Alert if readiness score drops >5 points

### Enterprise
- Unlimited sources; custom connectors
- Weekly monitoring
- Dedicated Slack/email channel

## Escalation

| Issue | Owner | SLA |
|-------|-------|-----|
| Pipeline failure | Ops | 4 hours |
| Drift alert | Account lead | 24 hours |
| Connector auth | Engineering | 48 hours |
