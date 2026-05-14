from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.models import (
    AssetStatus, AssetType, ComplianceStatus,
    JobStatus, PolicySeverity, SensitivityLevel, UserRole,
)


# ── Shared ──────────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[Any]


# ── Auth ────────────────────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8)
    role: UserRole = UserRole.ANALYST


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Data Assets ─────────────────────────────────────────────────────────────

class DataAssetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    asset_type: AssetType
    source_system: str = Field(min_length=1, max_length=255)
    schema_name: Optional[str] = None
    table_name: Optional[str] = None
    location_uri: Optional[str] = None
    sensitivity: SensitivityLevel = SensitivityLevel.INTERNAL
    domain: Optional[str] = None
    steward_email: Optional[EmailStr] = None
    tags: List[str] = []
    contains_pii: bool = False
    gdpr_basis: Optional[str] = None
    row_count: Optional[int] = Field(None, ge=0)
    column_count: Optional[int] = Field(None, ge=0)
    metadata_json: Dict[str, Any] = {}


class DataAssetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[AssetStatus] = None
    sensitivity: Optional[SensitivityLevel] = None
    domain: Optional[str] = None
    steward_email: Optional[EmailStr] = None
    tags: Optional[List[str]] = None
    contains_pii: Optional[bool] = None
    gdpr_basis: Optional[str] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    metadata_json: Optional[Dict[str, Any]] = None


class DataAssetResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    asset_type: AssetType
    status: AssetStatus
    sensitivity: SensitivityLevel
    source_system: str
    schema_name: Optional[str]
    table_name: Optional[str]
    domain: Optional[str]
    steward_email: Optional[str]
    tags: List[str]
    contains_pii: bool
    gdpr_basis: Optional[str]
    row_count: Optional[int]
    column_count: Optional[int]
    created_at: datetime
    updated_at: datetime
    last_scanned_at: Optional[datetime]

    model_config = {"from_attributes": True}


class DataAssetListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[DataAssetResponse]


# ── Governance Policies ─────────────────────────────────────────────────────

class PolicyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    category: str
    severity: PolicySeverity
    rule_type: str
    rule_definition: Dict[str, Any]
    applies_to_types: List[str] = []
    applies_to_domains: List[str] = []
    remediation_hint: Optional[str] = None


class PolicyResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    category: str
    severity: PolicySeverity
    rule_type: str
    rule_definition: Dict[str, Any]
    is_active: bool
    applies_to_types: List[str]
    applies_to_domains: List[str]
    remediation_hint: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Compliance ──────────────────────────────────────────────────────────────

class ComplianceScanRequest(BaseModel):
    policy_ids: Optional[List[UUID]] = None   # None = run all active policies
    async_mode: bool = True


class ComplianceResultResponse(BaseModel):
    id: UUID
    asset_id: UUID
    policy_id: UUID
    job_id: Optional[str]
    status: ComplianceStatus
    score: Optional[float]
    details: Dict[str, Any]
    violation_count: int
    evaluated_at: datetime

    model_config = {"from_attributes": True}


# ── Jobs ────────────────────────────────────────────────────────────────────

class JobResponse(BaseModel):
    id: UUID
    celery_task_id: Optional[str]
    job_type: str
    status: JobStatus
    asset_id: Optional[UUID]
    parameters: Dict[str, Any]
    result_summary: Dict[str, Any]
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Reports ─────────────────────────────────────────────────────────────────

class ComplianceSummaryResponse(BaseModel):
    total_assets: int
    assets_scanned: int
    overall_compliance_rate: float          # 0.0 – 1.0
    critical_violations: int
    high_violations: int
    pii_assets_classified: int
    pii_assets_unclassified: int
    assets_by_sensitivity: Dict[str, int]
    assets_by_status: Dict[str, int]
    top_failing_policies: List[Dict[str, Any]]
    scan_coverage_pct: float
