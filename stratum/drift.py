"""Schema drift detection between pipeline runs."""

from __future__ import annotations

from datetime import datetime, timezone

from stratum.models import DatasetProfile, DriftReport, PipelineResult


def detect_drift(
    current: DatasetProfile,
    previous: PipelineResult,
    *,
    pipeline_id: str,
) -> DriftReport | None:
    if not previous.profile:
        return None

    prev = previous.profile
    prev_score = prev.readiness.total if prev.readiness else prev.overall_quality_score
    curr_score = current.readiness.total if current.readiness else current.overall_quality_score
    delta = round(curr_score - prev_score, 1)

    prev_cols = {c.name for c in prev.columns}
    curr_cols = {c.name for c in current.columns}
    added = curr_cols - prev_cols
    removed = prev_cols - curr_cols
    column_changes = []
    if added:
        column_changes.append(f"Added columns: {', '.join(sorted(added))}")
    if removed:
        column_changes.append(f"Removed columns: {', '.join(sorted(removed))}")

    alerts: list[str] = []
    if delta < -5:
        alerts.append(f"Data Readiness Score dropped {abs(delta):.1f} points since last run.")
    if current.duplicate_row_rate > prev.duplicate_row_rate + 0.05:
        alerts.append("Duplicate row rate increased significantly.")
    if added or removed:
        alerts.append("Schema structure changed — review downstream AI integrations.")

    prev_by_name = {c.name: c for c in prev.columns}
    for col in current.columns:
        old = prev_by_name.get(col.name)
        if old and abs(col.null_rate - old.null_rate) > 0.15:
            alerts.append(f"Null rate shifted in '{col.name}' ({old.null_rate:.0%} → {col.null_rate:.0%}).")

    if not alerts and abs(delta) < 1 and not column_changes:
        return None

    return DriftReport(
        pipeline_id=pipeline_id,
        previous_pipeline_id=previous.pipeline_id,
        previous_score=prev_score,
        current_score=curr_score,
        score_delta=delta,
        column_changes=column_changes,
        alerts=alerts,
        detected_at=datetime.now(timezone.utc),
    )
