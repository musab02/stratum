"""SQLite persistence — clients, users, engagements, pipelines, audit logs."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import JSON, Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from stratum.auth import hash_password
from stratum.models import (
    AuditEvent,
    ClientCreate,
    ClientOut,
    EngagementCreate,
    EngagementOut,
    EngagementStatus,
    EngagementTier,
    PipelineResult,
    UserCreate,
    UserOut,
    UserRole,
)
from stratum.packages import get_package


class Base(DeclarativeBase):
    pass


class ClientRow(Base):
    __tablename__ = "clients"

    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    industry = Column(String(255), default="")
    employee_count = Column(Integer, default=100)
    contact_email = Column(String(255), default="")
    created_at = Column(DateTime(timezone=True), nullable=False)


class UserRow(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default=UserRole.CLIENT.value)
    client_id = Column(String(36), nullable=True, index=True)
    full_name = Column(String(255), default="")
    created_at = Column(DateTime(timezone=True), nullable=False)


class EngagementRow(Base):
    __tablename__ = "engagements"

    id = Column(String(36), primary_key=True)
    client_id = Column(String(36), nullable=False, index=True)
    tier = Column(String(32), nullable=False)
    status = Column(String(32), nullable=False, default=EngagementStatus.PROSPECT.value)
    setup_fee_usd = Column(Integer, nullable=False)
    monthly_retainer_usd = Column(Integer, nullable=False)
    data_sources_json = Column(Text, default="[]")
    metadata_json = Column(Text, default="{}")
    stripe_subscription_id = Column(String(255), nullable=True)
    stripe_customer_id = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False)


class PipelineRow(Base):
    __tablename__ = "pipelines"

    id = Column(String(36), primary_key=True)
    engagement_id = Column(String(36), nullable=True, index=True)
    user_id = Column(String(36), nullable=True, index=True)
    source_path = Column(Text, nullable=False)
    result_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class AuditLogRow(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True)
    pipeline_id = Column(String(36), nullable=False, index=True)
    user_id = Column(String(36), nullable=True, index=True)
    event_type = Column(String(64), nullable=False)
    step = Column(String(64), default="")
    action = Column(String(255), nullable=False)
    details_json = Column(Text, default="{}")
    rows_affected = Column(Integer, default=0)
    columns_affected_json = Column(Text, default="[]")
    created_at = Column(DateTime(timezone=True), nullable=False)


TIER_PRICING = {
    EngagementTier.STARTER: {
        "setup": get_package(EngagementTier.STARTER).setup_fee_usd,
        "retainer": get_package(EngagementTier.STARTER).monthly_retainer_usd,
    },
    EngagementTier.GROWTH: {
        "setup": get_package(EngagementTier.GROWTH).setup_fee_usd,
        "retainer": get_package(EngagementTier.GROWTH).monthly_retainer_usd,
    },
    EngagementTier.ENTERPRISE: {
        "setup": get_package(EngagementTier.ENTERPRISE).setup_fee_usd,
        "retainer": get_package(EngagementTier.ENTERPRISE).monthly_retainer_usd,
    },
}


class StratumStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{self.db_path}", future=True)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False)
        self._ensure_admin_user()

    def _session(self) -> Session:
        return self.SessionLocal()

    def _ensure_admin_user(self) -> None:
        email = os.getenv("STRATUM_ADMIN_EMAIL", "admin@stratum.local")
        password = os.getenv("STRATUM_ADMIN_PASSWORD", "stratum-admin-change-me")
        with self._session() as session:
            if session.query(UserRow).filter(UserRow.email == email).first():
                return
            session.add(
                UserRow(
                    id=str(uuid.uuid4()),
                    email=email,
                    password_hash=hash_password(password),
                    role=UserRole.ADMIN.value,
                    full_name="Stratum Admin",
                    created_at=datetime.now(timezone.utc),
                )
            )
            session.commit()

    # --- Users ---

    def create_user(self, payload: UserCreate) -> UserOut:
        with self._session() as session:
            if session.query(UserRow).filter(UserRow.email == payload.email).first():
                raise ValueError("Email already registered")
            row = UserRow(
                id=str(uuid.uuid4()),
                email=str(payload.email),
                password_hash=hash_password(payload.password),
                role=payload.role.value,
                client_id=payload.client_id,
                full_name=payload.full_name,
                created_at=datetime.now(timezone.utc),
            )
            session.add(row)
            session.commit()
            return _user_out(row)

    def get_user_by_email(self, email: str) -> UserRow | None:
        with self._session() as session:
            return session.query(UserRow).filter(UserRow.email == email).first()

    def get_user(self, user_id: str) -> UserOut | None:
        with self._session() as session:
            row = session.query(UserRow).filter(UserRow.id == user_id).first()
            return _user_out(row) if row else None

    def list_users(self) -> list[UserOut]:
        with self._session() as session:
            rows = session.query(UserRow).order_by(UserRow.created_at.desc()).all()
            return [_user_out(r) for r in rows]

    # --- Clients ---

    def create_client(self, payload: ClientCreate) -> ClientOut:
        now = datetime.now(timezone.utc)
        row = ClientRow(
            id=str(uuid.uuid4()),
            name=payload.name,
            industry=payload.industry,
            employee_count=payload.employee_count,
            contact_email=payload.contact_email,
            created_at=now,
        )
        with self._session() as session:
            session.add(row)
            session.commit()
            return _client_out(row)

    def list_clients(self) -> list[ClientOut]:
        with self._session() as session:
            rows = session.query(ClientRow).order_by(ClientRow.created_at.desc()).all()
            return [_client_out(r) for r in rows]

    # --- Engagements ---

    def create_engagement(self, payload: EngagementCreate) -> EngagementOut:
        pkg = get_package(payload.tier)
        setup = payload.setup_fee_usd if payload.setup_fee_usd is not None else pkg.setup_fee_usd
        retainer = (
            payload.monthly_retainer_usd
            if payload.monthly_retainer_usd is not None
            else pkg.monthly_retainer_usd
        )
        now = datetime.now(timezone.utc)
        row = EngagementRow(
            id=str(uuid.uuid4()),
            client_id=payload.client_id,
            tier=payload.tier.value,
            status=EngagementStatus.SETUP.value,
            setup_fee_usd=setup,
            monthly_retainer_usd=retainer,
            data_sources_json=json.dumps(payload.data_sources),
            metadata_json="{}",
            created_at=now,
        )
        with self._session() as session:
            session.add(row)
            session.commit()
            return _engagement_out(row)

    def list_engagements(self) -> list[EngagementOut]:
        with self._session() as session:
            rows = session.query(EngagementRow).order_by(EngagementRow.created_at.desc()).all()
            return [_engagement_out(r) for r in rows]

    def update_engagement_stripe(
        self,
        engagement_id: str,
        *,
        subscription_id: str | None = None,
        customer_id: str | None = None,
        status: EngagementStatus | None = None,
    ) -> EngagementOut | None:
        with self._session() as session:
            row = session.query(EngagementRow).filter(EngagementRow.id == engagement_id).first()
            if not row:
                return None
            if subscription_id:
                row.stripe_subscription_id = subscription_id
            if customer_id:
                row.stripe_customer_id = customer_id
            if status:
                row.status = status.value
            session.commit()
            return _engagement_out(row)

    # --- Pipelines ---

    def save_pipeline(
        self,
        result: PipelineResult,
        *,
        source_path: str,
        engagement_id: str | None = None,
        user_id: str | None = None,
    ) -> str:
        now = datetime.now(timezone.utc)
        row = PipelineRow(
            id=result.pipeline_id,
            engagement_id=engagement_id,
            user_id=user_id,
            source_path=source_path,
            result_json=result.model_dump(mode="json"),
            created_at=now,
        )
        with self._session() as session:
            session.add(row)
            for event in result.audit_log:
                session.add(
                    AuditLogRow(
                        id=event.id,
                        pipeline_id=result.pipeline_id,
                        user_id=event.user_id or user_id,
                        event_type=event.event_type.value,
                        step=event.step,
                        action=event.action,
                        details_json=json.dumps(event.details),
                        rows_affected=event.rows_affected,
                        columns_affected_json=json.dumps(event.columns_affected),
                        created_at=event.created_at,
                    )
                )
            session.commit()
            return row.id

    def list_pipelines(
        self,
        engagement_id: str | None = None,
        user_id: str | None = None,
        limit: int = 50,
    ) -> list[PipelineResult]:
        with self._session() as session:
            q = session.query(PipelineRow).order_by(PipelineRow.created_at.desc())
            if engagement_id:
                q = q.filter(PipelineRow.engagement_id == engagement_id)
            if user_id:
                q = q.filter(PipelineRow.user_id == user_id)
            rows = q.limit(limit).all()
            return [PipelineResult.model_validate(r.result_json) for r in rows]

    def get_pipeline(self, pipeline_id: str) -> PipelineResult | None:
        with self._session() as session:
            row = session.query(PipelineRow).filter(PipelineRow.id == pipeline_id).first()
            if not row:
                return None
            return PipelineResult.model_validate(row.result_json)

    def get_latest_pipeline_for_engagement(self, engagement_id: str) -> PipelineResult | None:
        with self._session() as session:
            row = (
                session.query(PipelineRow)
                .filter(PipelineRow.engagement_id == engagement_id)
                .order_by(PipelineRow.created_at.desc())
                .first()
            )
            if not row:
                return None
            return PipelineResult.model_validate(row.result_json)

    # --- Audit ---

    def list_audit_logs(
        self,
        *,
        pipeline_id: str | None = None,
        limit: int = 200,
    ) -> list[AuditEvent]:
        with self._session() as session:
            q = session.query(AuditLogRow).order_by(AuditLogRow.created_at.desc())
            if pipeline_id:
                q = q.filter(AuditLogRow.pipeline_id == pipeline_id)
            rows = q.limit(limit).all()
            return [_audit_out(r) for r in rows]

    # --- Admin stats ---

    def admin_stats(self) -> dict:
        with self._session() as session:
            pipelines = session.query(PipelineRow).all()
            scores = []
            for p in pipelines:
                result = PipelineResult.model_validate(p.result_json)
                if result.profile and result.profile.readiness:
                    scores.append(result.profile.readiness.total)
                elif result.profile:
                    scores.append(result.profile.overall_quality_score)

            active = (
                session.query(EngagementRow)
                .filter(EngagementRow.status == EngagementStatus.ACTIVE_RETAINER.value)
                .count()
            )
            return {
                "clients": session.query(ClientRow).count(),
                "engagements": session.query(EngagementRow).count(),
                "pipelines": len(pipelines),
                "users": session.query(UserRow).count(),
                "avg_readiness_score": round(sum(scores) / len(scores), 1) if scores else None,
                "active_retainers": active,
            }


def _client_out(row: ClientRow) -> ClientOut:
    return ClientOut(
        id=row.id,
        name=row.name,
        industry=row.industry or "",
        employee_count=row.employee_count or 0,
        contact_email=row.contact_email or "",
        created_at=row.created_at,
    )


def _user_out(row: UserRow) -> UserOut:
    return UserOut(
        id=row.id,
        email=row.email,
        role=UserRole(row.role),
        client_id=row.client_id,
        full_name=row.full_name or "",
        created_at=row.created_at,
    )


def _engagement_out(row: EngagementRow) -> EngagementOut:
    return EngagementOut(
        id=row.id,
        client_id=row.client_id,
        tier=EngagementTier(row.tier),
        status=EngagementStatus(row.status),
        setup_fee_usd=row.setup_fee_usd,
        monthly_retainer_usd=row.monthly_retainer_usd,
        data_sources=json.loads(row.data_sources_json or "[]"),
        created_at=row.created_at,
        metadata=json.loads(row.metadata_json or "{}"),
        stripe_subscription_id=row.stripe_subscription_id,
    )


def _audit_out(row: AuditLogRow) -> AuditEvent:
    from stratum.models import AuditEventType

    return AuditEvent(
        id=row.id,
        pipeline_id=row.pipeline_id,
        user_id=row.user_id,
        event_type=AuditEventType(row.event_type),
        step=row.step or "",
        action=row.action,
        details=json.loads(row.details_json or "{}"),
        rows_affected=row.rows_affected or 0,
        columns_affected=json.loads(row.columns_affected_json or "[]"),
        created_at=row.created_at,
    )
