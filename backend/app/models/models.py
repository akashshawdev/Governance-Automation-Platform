import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Text, Boolean, DateTime, Enum,
    Integer, Float, ForeignKey, JSON, Index,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.base import Base


def utcnow():
    return datetime.now(timezone.utc)


# ── Enums ──────────────────────────────────────────────────────────────────

class SensitivityLevel(str, enum.Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class AssetType(str, enum.Enum):
    TABLE = "table"
    VIEW = "view"
    API = "api"
    FILE = "file"
    STREAM = "stream"


class AssetStatus(str, enum.Enum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    UNDER_REVIEW = "under_review"
    ARCHIVED = "archived"


class PolicySeverity(str, enum.Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ComplianceStatus(str, enum.Enum):
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"
    SKIPPED = "skipped"


class JobStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    AUDITOR = "auditor"


# ── Models ─────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.ANALYST, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    last_login = Column(DateTime(timezone=True), nullable=True)

    assets = relationship("DataAsset", back_populates="owner", lazy="selectin")


class DataAsset(Base):
    """
    Central inventory record for every data asset in the estate.
    Each row represents a table, view, file, API, or stream.
    """
    __tablename__ = "data_assets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    asset_type = Column(Enum(AssetType), nullable=False)
    status = Column(Enum(AssetStatus), default=AssetStatus.ACTIVE, nullable=False)
    sensitivity = Column(Enum(SensitivityLevel), default=SensitivityLevel.INTERNAL, nullable=False)

    # Location / source
    source_system = Column(String(255), nullable=False)   # e.g. "payments_db", "crm_api"
    schema_name = Column(String(255), nullable=True)
    table_name = Column(String(255), nullable=True)
    location_uri = Column(String(512), nullable=True)

    # Ownership
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    owner = relationship("User", back_populates="assets")
    domain = Column(String(100), nullable=True)          # e.g. "payments", "customers"
    steward_email = Column(String(255), nullable=True)

    # Metadata
    row_count = Column(Integer, nullable=True)
    column_count = Column(Integer, nullable=True)
    tags = Column(JSON, default=list)                    # ["pii", "financial", "gdpr"]
    metadata_json = Column(JSON, default=dict)
    contains_pii = Column(Boolean, default=False)
    gdpr_basis = Column(String(100), nullable=True)      # e.g. "legitimate_interest"

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    last_scanned_at = Column(DateTime(timezone=True), nullable=True)

    compliance_results = relationship("ComplianceResult", back_populates="asset", lazy="selectin")

    __table_args__ = (
        Index("ix_data_assets_source_system", "source_system"),
        Index("ix_data_assets_sensitivity", "sensitivity"),
        Index("ix_data_assets_contains_pii", "contains_pii"),
    )


class GovernancePolicy(Base):
    """
    A governance-as-code rule that can be evaluated against data assets.
    Policies are synced from YAML files in /policies/*.yaml.
    """
    __tablename__ = "governance_policies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=False)       # "pii", "quality", "retention"
    severity = Column(Enum(PolicySeverity), nullable=False)
    rule_type = Column(String(100), nullable=False)      # "metadata_check", "sql_check", "column_check"
    rule_definition = Column(JSON, nullable=False)       # structured rule payload
    is_active = Column(Boolean, default=True)
    applies_to_types = Column(JSON, default=list)        # ["table", "view"]
    applies_to_domains = Column(JSON, default=list)      # ["payments", "customers"]
    remediation_hint = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    results = relationship("ComplianceResult", back_populates="policy", lazy="selectin")


class ComplianceResult(Base):
    """
    Audit trail of every policy evaluation run against a data asset.
    Append-only — old results are never deleted.
    """
    __tablename__ = "compliance_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("data_assets.id"), nullable=False)
    policy_id = Column(UUID(as_uuid=True), ForeignKey("governance_policies.id"), nullable=False)
    job_id = Column(String(255), nullable=True)          # Celery task ID
    status = Column(Enum(ComplianceStatus), nullable=False)
    score = Column(Float, nullable=True)                 # 0.0 – 1.0
    details = Column(JSON, default=dict)                 # check-specific diagnostics
    violation_count = Column(Integer, default=0)
    evaluated_at = Column(DateTime(timezone=True), default=utcnow)

    asset = relationship("DataAsset", back_populates="compliance_results")
    policy = relationship("GovernancePolicy", back_populates="results")

    __table_args__ = (
        Index("ix_compliance_results_asset_id", "asset_id"),
        Index("ix_compliance_results_status", "status"),
        Index("ix_compliance_results_evaluated_at", "evaluated_at"),
    )


class GovernanceJob(Base):
    """Tracks async governance scan jobs dispatched to Celery workers."""
    __tablename__ = "governance_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    celery_task_id = Column(String(255), unique=True, nullable=True)
    job_type = Column(String(100), nullable=False)       # "full_scan", "pii_scan", "quality_check"
    status = Column(Enum(JobStatus), default=JobStatus.PENDING, nullable=False)
    triggered_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("data_assets.id"), nullable=True)
    parameters = Column(JSON, default=dict)
    result_summary = Column(JSON, default=dict)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
