"""Immutable audit trail for every pipeline transformation."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from stratum.models import AuditEvent, AuditEventType


class AuditTrail:
    """Collects ordered audit events during a pipeline run."""

    def __init__(self, *, pipeline_id: str, user_id: str | None = None):
        self.pipeline_id = pipeline_id
        self.user_id = user_id
        self.events: list[AuditEvent] = []

    def log(
        self,
        event_type: AuditEventType,
        action: str,
        *,
        step: str = "",
        details: dict[str, Any] | None = None,
        rows_affected: int = 0,
        columns_affected: list[str] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            id=str(uuid.uuid4()),
            pipeline_id=self.pipeline_id,
            user_id=self.user_id,
            event_type=event_type,
            step=step,
            action=action,
            details=details or {},
            rows_affected=rows_affected,
            columns_affected=columns_affected or [],
            created_at=datetime.now(timezone.utc),
        )
        self.events.append(event)
        return event

    def to_list(self) -> list[AuditEvent]:
        return list(self.events)
