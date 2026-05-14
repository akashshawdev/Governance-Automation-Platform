"""
Unit tests for core governance services.
Run: pytest tests/ -v --cov=app
"""
import pytest
from unittest.mock import MagicMock
from uuid import uuid4

from app.models.models import (
    DataAsset, GovernancePolicy, AssetType, AssetStatus,
    SensitivityLevel, PolicySeverity, ComplianceStatus,
)
from app.services.compliance_service import ComplianceService
from app.utils.pii_classifier import PIIClassifier
from app.utils.metadata_validator import MetadataValidator


# ── Fixtures ────────────────────────────────────────────────────────────────

def make_asset(**kwargs) -> DataAsset:
    defaults = dict(
        id=uuid4(),
        name="test_customers",
        asset_type=AssetType.TABLE,
        status=AssetStatus.ACTIVE,
        sensitivity=SensitivityLevel.CONFIDENTIAL,
        source_system="crm_db",
        description="Customer master data",
        steward_email="owner@example.com",
        domain="customers",
        contains_pii=True,
        gdpr_basis="contract",
        row_count=5000,
        column_count=12,
        tags=["pii", "gdpr"],
        metadata_json={},
    )
    defaults.update(kwargs)
    asset = MagicMock(spec=DataAsset)
    for k, v in defaults.items():
        setattr(asset, k, v)
    return asset


def make_policy(rule_type: str, definition: dict, severity=PolicySeverity.HIGH) -> GovernancePolicy:
    policy = MagicMock(spec=GovernancePolicy)
    policy.id = uuid4()
    policy.rule_type = rule_type
    policy.rule_definition = definition
    policy.severity = severity
    policy.is_active = True
    return policy


# ── ComplianceService Tests ──────────────────────────────────────────────────

class TestMetadataCheck:
    def test_passes_when_all_fields_present(self):
        asset = make_asset()
        policy = make_policy("metadata_check", {
            "required_fields": ["description", "steward_email", "gdpr_basis"],
            "pii_must_have_basis": True,
        })
        status, score, details, violations = ComplianceService._evaluate(asset, policy)
        assert status == ComplianceStatus.PASS
        assert violations == 0
        assert score == 1.0

    def test_fails_when_description_missing(self):
        asset = make_asset(description=None)
        policy = make_policy("metadata_check", {
            "required_fields": ["description", "steward_email"],
        })
        status, score, details, violations = ComplianceService._evaluate(asset, policy)
        assert status == ComplianceStatus.FAIL
        assert violations == 1
        assert details["description"] == "missing"

    def test_fails_pii_without_gdpr_basis(self):
        asset = make_asset(contains_pii=True, gdpr_basis=None)
        policy = make_policy("metadata_check", {
            "required_fields": [],
            "pii_must_have_basis": True,
        })
        status, score, details, violations = ComplianceService._evaluate(asset, policy)
        assert status == ComplianceStatus.FAIL
        assert violations == 1
        assert "gdpr_basis_for_pii" in details


class TestColumnCheck:
    def test_flags_untagged_pii_columns(self):
        asset = make_asset(metadata_json={
            "columns": [
                {"name": "email_address", "sensitivity": "internal"},   # PII, not tagged
                {"name": "account_balance", "sensitivity": "internal"},  # not PII
            ]
        })
        policy = make_policy("column_check", {
            "pii_columns_must_be_tagged": ["email", "phone", "name"],
        })
        status, score, details, violations = ComplianceService._evaluate(asset, policy)
        assert status == ComplianceStatus.FAIL
        assert "email_address" in details["pii_columns_untagged"]

    def test_passes_when_pii_columns_tagged(self):
        asset = make_asset(metadata_json={
            "columns": [
                {"name": "email_address", "sensitivity": "confidential"},
                {"name": "created_at", "sensitivity": "internal"},
            ]
        })
        policy = make_policy("column_check", {
            "pii_columns_must_be_tagged": ["email"],
        })
        status, score, details, violations = ComplianceService._evaluate(asset, policy)
        assert status == ComplianceStatus.PASS
        assert violations == 0

    def test_skips_when_no_column_metadata(self):
        asset = make_asset(metadata_json={})
        policy = make_policy("column_check", {"pii_columns_must_be_tagged": ["email"]})
        status, score, details, violations = ComplianceService._evaluate(asset, policy)
        assert status == ComplianceStatus.SKIPPED


class TestQualityCheck:
    def test_fails_when_row_count_missing(self):
        asset = make_asset(row_count=None)
        policy = make_policy("quality_check", {
            "require_row_count_populated": True,
            "min_row_count": 1,
        })
        status, score, details, violations = ComplianceService._evaluate(asset, policy)
        assert status == ComplianceStatus.FAIL
        assert violations >= 1

    def test_fails_null_rate_exceeded(self):
        asset = make_asset(metadata_json={"null_rate": 0.15})
        policy = make_policy("quality_check", {"max_null_rate": 0.05})
        status, score, details, violations = ComplianceService._evaluate(asset, policy)
        assert status == ComplianceStatus.FAIL

    def test_passes_within_thresholds(self):
        asset = make_asset(row_count=10000, metadata_json={"null_rate": 0.01})
        policy = make_policy("quality_check", {
            "require_row_count_populated": True,
            "min_row_count": 100,
            "max_null_rate": 0.05,
        })
        status, score, details, violations = ComplianceService._evaluate(asset, policy)
        assert status == ComplianceStatus.PASS


# ── PIIClassifier Tests ──────────────────────────────────────────────────────

class TestPIIClassifier:
    def setup_method(self):
        self.clf = PIIClassifier()

    def test_detects_email_by_keyword(self):
        result = self.clf.classify_column("email_address")
        assert result.is_pii is True
        assert result.pii_category == "email"
        assert result.detection_method == "keyword"

    def test_detects_ssn_as_restricted(self):
        result = self.clf.classify_column("ssn")
        assert result.is_pii is True
        assert result.recommended_sensitivity == "restricted"

    def test_non_pii_column(self):
        result = self.clf.classify_column("created_at")
        assert result.is_pii is False
        assert result.recommended_sensitivity == "internal"

    def test_pattern_detection_on_samples(self):
        result = self.clf.classify_column("field_x", sample_values=[
            "not-an-email", "user@example.com", "another_val"
        ])
        assert result.is_pii is True
        assert result.detection_method == "pattern"

    def test_classify_asset_marks_contains_pii(self):
        report = self.clf.classify_asset("customers", [
            {"name": "full_name"},
            {"name": "email_address"},
            {"name": "account_balance"},
        ])
        assert report.contains_pii is True
        assert "full_name" in report.pii_column_names
        assert "email_address" in report.pii_column_names


# ── MetadataValidator Tests ──────────────────────────────────────────────────

class TestMetadataValidator:
    def setup_method(self):
        self.validator = MetadataValidator()

    def _good_asset(self, **overrides):
        base = {
            "name": "payments_transactions",
            "description": "Core payments transaction ledger with full audit trail",
            "steward_email": "payments-team@example.com",
            "domain": "payments",
            "sensitivity": "confidential",
            "contains_pii": True,
            "gdpr_basis": "contract",
            "row_count": 250000,
            "column_count": 18,
            "tags": ["financial", "gdpr"],
        }
        base.update(overrides)
        return base

    def test_perfect_asset_passes_all(self):
        report = self.validator.validate(self._good_asset())
        assert report.overall_status == "pass"
        assert report.failed == 0

    def test_missing_description_fails(self):
        report = self.validator.validate(self._good_asset(description=""))
        failed_checks = [r.check_name for r in report.results if not r.passed]
        assert any("description" in c for c in failed_checks)

    def test_pii_without_gdpr_basis_is_critical(self):
        report = self.validator.validate(self._good_asset(gdpr_basis=None, contains_pii=True))
        critical_fails = [r for r in report.results if not r.passed and r.severity == "critical"]
        assert len(critical_fails) > 0

    def test_missing_sensitivity_is_critical(self):
        report = self.validator.validate(self._good_asset(sensitivity=None))
        assert report.overall_status == "fail"

    def test_score_is_between_0_and_1(self):
        report = self.validator.validate(self._good_asset(description=None, steward_email=None))
        assert 0.0 <= report.score <= 1.0
