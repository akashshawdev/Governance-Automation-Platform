"""
Metadata Validation Utility
============================
Runs schema-level and statistical checks on data asset metadata.
Returns structured ValidationReport objects suitable for API responses
and compliance audit trails.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import re


@dataclass
class CheckResult:
    check_name: str
    passed: bool
    severity: str            # "critical" | "high" | "medium" | "low" | "info"
    message: str
    value: Optional[Any] = None
    expected: Optional[Any] = None


@dataclass
class ValidationReport:
    asset_name: str
    total_checks: int = 0
    passed: int = 0
    failed: int = 0
    results: List[CheckResult] = field(default_factory=list)

    @property
    def score(self) -> float:
        return round(self.passed / self.total_checks, 4) if self.total_checks else 1.0

    @property
    def overall_status(self) -> str:
        critical_fails = [r for r in self.results if not r.passed and r.severity == "critical"]
        if critical_fails:
            return "fail"
        high_fails = [r for r in self.results if not r.passed and r.severity == "high"]
        if high_fails:
            return "warning"
        return "pass" if self.failed == 0 else "warning"

    def add(self, result: CheckResult):
        self.results.append(result)
        self.total_checks += 1
        if result.passed:
            self.passed += 1
        else:
            self.failed += 1


class MetadataValidator:
    """
    Validates a DataAsset's metadata against a configurable rule set.
    Instantiate with a rule config dict; call .validate(asset_dict).
    """

    DEFAULT_RULES = {
        "require_description": True,
        "require_steward_email": True,
        "require_domain": True,
        "require_sensitivity_label": True,
        "pii_must_have_gdpr_basis": True,
        "require_row_count": False,
        "require_column_count": True,
        "min_tag_count": 1,
        "valid_gdpr_bases": [
            "consent", "contract", "legal_obligation",
            "vital_interests", "public_task", "legitimate_interest",
        ],
        "valid_domains": [
            "payments", "customers", "risk", "compliance",
            "analytics", "operations", "marketing", "hr",
        ],
        "max_name_length": 128,
    }

    def __init__(self, rules: Optional[Dict] = None):
        self.rules = {**self.DEFAULT_RULES, **(rules or {})}

    def validate(self, asset: Dict[str, Any]) -> ValidationReport:
        report = ValidationReport(asset_name=asset.get("name", "unknown"))

        self._check_name(report, asset)
        self._check_description(report, asset)
        self._check_steward_email(report, asset)
        self._check_domain(report, asset)
        self._check_sensitivity(report, asset)
        self._check_pii_gdpr_basis(report, asset)
        self._check_row_count(report, asset)
        self._check_column_count(report, asset)
        self._check_tags(report, asset)

        return report

    def _check_name(self, report: ValidationReport, asset: dict):
        name = asset.get("name", "")
        max_len = self.rules["max_name_length"]
        if not name:
            report.add(CheckResult("asset_name_present", False, "critical", "Asset name is empty"))
        elif len(name) > max_len:
            report.add(CheckResult("asset_name_length", False, "medium",
                                   f"Name exceeds {max_len} chars", len(name), f"<={max_len}"))
        elif not re.match(r'^[a-zA-Z0-9_\-\. ]+$', name):
            report.add(CheckResult("asset_name_format", False, "low",
                                   "Name contains special characters"))
        else:
            report.add(CheckResult("asset_name_valid", True, "info", "Name is valid", name))

    def _check_description(self, report: ValidationReport, asset: dict):
        if not self.rules["require_description"]:
            return
        desc = asset.get("description") or ""
        if not desc.strip():
            report.add(CheckResult("description_present", False, "high",
                                   "Description is missing — required for discoverability"))
        elif len(desc.strip()) < 20:
            report.add(CheckResult("description_quality", False, "medium",
                                   "Description is too short (<20 chars)", len(desc)))
        else:
            report.add(CheckResult("description_present", True, "info", "Description present"))

    def _check_steward_email(self, report: ValidationReport, asset: dict):
        if not self.rules["require_steward_email"]:
            return
        email = asset.get("steward_email") or ""
        if not email:
            report.add(CheckResult("steward_email_present", False, "high",
                                   "No data steward assigned — asset is unowned"))
        elif not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            report.add(CheckResult("steward_email_format", False, "medium",
                                   f"Invalid email format: {email}"))
        else:
            report.add(CheckResult("steward_email_present", True, "info", "Steward assigned"))

    def _check_domain(self, report: ValidationReport, asset: dict):
        if not self.rules["require_domain"]:
            return
        domain = asset.get("domain") or ""
        valid = self.rules["valid_domains"]
        if not domain:
            report.add(CheckResult("domain_present", False, "medium", "Domain not assigned"))
        elif domain not in valid:
            report.add(CheckResult("domain_valid", False, "low",
                                   f"Unknown domain '{domain}'. Expected one of: {valid}", domain, valid))
        else:
            report.add(CheckResult("domain_valid", True, "info", f"Domain '{domain}' is valid"))

    def _check_sensitivity(self, report: ValidationReport, asset: dict):
        if not self.rules["require_sensitivity_label"]:
            return
        sensitivity = asset.get("sensitivity") or ""
        valid = ["public", "internal", "confidential", "restricted"]
        if not sensitivity:
            report.add(CheckResult("sensitivity_label_present", False, "critical",
                                   "No sensitivity classification — GDPR risk"))
        elif sensitivity not in valid:
            report.add(CheckResult("sensitivity_label_valid", False, "high",
                                   f"Unknown sensitivity '{sensitivity}'"))
        else:
            report.add(CheckResult("sensitivity_label_present", True, "info",
                                   f"Sensitivity: {sensitivity}"))

    def _check_pii_gdpr_basis(self, report: ValidationReport, asset: dict):
        if not self.rules["pii_must_have_gdpr_basis"]:
            return
        if not asset.get("contains_pii"):
            return
        basis = asset.get("gdpr_basis") or ""
        valid = self.rules["valid_gdpr_bases"]
        if not basis:
            report.add(CheckResult("gdpr_basis_present", False, "critical",
                                   "Asset contains PII but no GDPR lawful basis is declared"))
        elif basis not in valid:
            report.add(CheckResult("gdpr_basis_valid", False, "high",
                                   f"Invalid GDPR basis '{basis}'. Must be one of: {valid}"))
        else:
            report.add(CheckResult("gdpr_basis_valid", True, "info",
                                   f"GDPR basis: {basis}"))

    def _check_row_count(self, report: ValidationReport, asset: dict):
        if not self.rules["require_row_count"]:
            return
        row_count = asset.get("row_count")
        if row_count is None:
            report.add(CheckResult("row_count_present", False, "low", "row_count not populated"))
        else:
            report.add(CheckResult("row_count_present", True, "info", f"row_count: {row_count}"))

    def _check_column_count(self, report: ValidationReport, asset: dict):
        if not self.rules["require_column_count"]:
            return
        col_count = asset.get("column_count")
        if col_count is None:
            report.add(CheckResult("column_count_present", False, "medium",
                                   "column_count not populated"))
        elif col_count == 0:
            report.add(CheckResult("column_count_nonzero", False, "medium",
                                   "column_count is 0"))
        else:
            report.add(CheckResult("column_count_present", True, "info",
                                   f"column_count: {col_count}"))

    def _check_tags(self, report: ValidationReport, asset: dict):
        min_tags = self.rules["min_tag_count"]
        tags = asset.get("tags") or []
        if len(tags) < min_tags:
            report.add(CheckResult("tags_present", False, "low",
                                   f"Asset has {len(tags)} tags, minimum is {min_tags}",
                                   len(tags), f">={min_tags}"))
        else:
            report.add(CheckResult("tags_present", True, "info",
                                   f"{len(tags)} tag(s) present"))


# Module-level singleton with default rules
default_validator = MetadataValidator()
