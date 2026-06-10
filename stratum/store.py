"""SQLite persistence for clients, engagements, and pipeline runs."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from stratum.models import (
    ClientCreate,
    ClientOut,
    EngagementCreate,
    EngagementOut,
    EngagementStatus,
    EngagementTier,
    PipelineResult,
)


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
    created_at = Column(DateTime(timezone=True), nullable=False)


class PipelineRow(Base):
    __tablename__ = "pipelines"

    id = Column(String(36), primary_key=True)
    engagement_id = Column(String(36), nullable=True, index=True)
    source_path = Column(Text, nullable=False)
    result_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


TIER_PRICING = {
    EngagementTier.STARTER: {"setup": 5_000, "retainer": 1_500},
    EngagementTier.GROWTH: {"setup": 12_000, "retainer": 3_500},
    EngagementTier.ENTERPRISE: {"setup": 20_000, "retainer": 6_500},
}


class StratumStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{self.db_path}", future=True)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False)

    def _session(self) -> Session:
        return self.SessionLocal()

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

    def create_engagement(self, payload: EngagementCreate) -> EngagementOut:
        pricing = TIER_PRICING[payload.tier]
        setup = payload.setup_fee_usd if payload.setup_fee_usd is not None else pricing["setup"]
        retainer = (
            payload.monthly_retainer_usd
            if payload.monthly_retainer_usd is not None
            else pricing["retainer"]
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

    def save_pipeline(
        self,
        result: PipelineResult,
        *,
        source_path: str,
        engagement_id: str | None = None,
    ) -> str:
        now = datetime.now(timezone.utc)
        row = PipelineRow(
            id=result.pipeline_id,
            engagement_id=engagement_id,
            source_path=source_path,
            result_json=result.model_dump(mode="json"),
            created_at=now,
        )
        with self._session() as session:
            session.add(row)
            session.commit()
            return row.id

    def list_pipelines(self, engagement_id: str | None = None) -> list[PipelineResult]:
        with self._session() as session:
            q = session.query(PipelineRow).order_by(PipelineRow.created_at.desc())
            if engagement_id:
                q = q.filter(PipelineRow.engagement_id == engagement_id)
            rows = q.all()
            return [PipelineResult.model_validate(r.result_json) for r in rows]

    def get_pipeline(self, pipeline_id: str) -> PipelineResult | None:
        with self._session() as session:
            row = session.query(PipelineRow).filter(PipelineRow.id == pipeline_id).first()
            if not row:
                return None
            return PipelineResult.model_validate(row.result_json)


def _client_out(row: ClientRow) -> ClientOut:
    return ClientOut(
        id=row.id,
        name=row.name,
        industry=row.industry or "",
        employee_count=row.employee_count or 0,
        contact_email=row.contact_email or "",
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
    )
