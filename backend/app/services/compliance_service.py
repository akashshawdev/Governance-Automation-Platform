"""
Compliance Service
==================
Evaluates governance policies against data assets and persists results.
Supports three rule types:
  - metadata_check  : inspects asset metadata fields
  - column_check    : checks column-level metadata (names, types, sensitivity)
  - quality_check   : validates statistical quality metrics (null rate, row count)
"""
from typing import List, Optional, Tuple
from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.models import (
    ComplianceResult, ComplianceStatus, DataAsset,
    GovernancePolicy, PolicySeverity,
)


class ComplianceService:

    @staticmethod
    async def run_scan(
        db: AsyncSession,
        asset: DataAsset,
        policies: List[GovernancePolicy],
        job_id: Optional[str] = None,
    ) -> List[ComplianceResult]:
        """
        Evaluate every supplied policy against the given asset.
        Returns a list of persisted ComplianceResult records.
        """
        results = []
        for policy in policies:
            status, score, details, violations = ComplianceService._evaluate(asset, policy)
            result = ComplianceResult(
                asset_id=asset.id,
                policy_id=policy.id,
                job_id=job_id,
                status=status,
                score=score,
                details=details,
                violation_count=violations,
                evaluated_at=datetime.now(timezone.utc),
            )
            db.add(result)
            results.append(result)

        await db.flush()
        return results

    @staticmethod
    def _evaluate(
        asset: DataAsset,
        policy: GovernancePolicy,
    ) -> Tuple[ComplianceStatus, float, dict, int]:
        """
        Dispatch to the correct rule evaluator.
        Returns (status, score, details, violation_count).
        """
        rule_type = policy.rule_type
        definition = policy.rule_definition

        if rule_type == "metadata_check":
            return ComplianceService._metadata_check(asset, definition)
        elif rule_type == "column_check":
            return ComplianceService._column_check(asset, definition)
        elif rule_type == "quality_check":
            return ComplianceService._quality_check(asset, definition)
        else:
            return ComplianceStatus.SKIPPED, None, {"reason": f"unknown rule_type: {rule_type}"}, 0

    # ── Rule Evaluators ────────────────────────────────────────────────────

    @staticmethod
    def _metadata_check(asset: DataAsset, definition: dict):
        """
        Checks that required metadata fields are populated.
        definition example:
            {
              "required_fields": ["description", "steward_email", "gdpr_basis"],
              "pii_must_have_basis": true
            }
        """
        violations = 0
        details = {}
        required = definition.get("required_fields", [])

        for field in required:
            value = getattr(asset, field, None)
            if not value:
                violations += 1
                details[field] = "missing"
            else:
                details[field] = "ok"

        if definition.get("pii_must_have_basis") and asset.contains_pii and not asset.gdpr_basis:
            violations += 1
            details["gdpr_basis_for_pii"] = "MISSING — asset contains PII but no GDPR lawful basis recorded"

        total_checks = len(required) + (1 if definition.get("pii_must_have_basis") else 0)
        score = max(0.0, 1.0 - violations / total_checks) if total_checks > 0 else 1.0
        status = ComplianceStatus.PASS if violations == 0 else ComplianceStatus.FAIL
        return status, round(score, 4), details, violations

    @staticmethod
    def _column_check(asset: DataAsset, definition: dict):
        """
        Checks column-level metadata stored in asset.metadata_json["columns"].
        definition example:
            {
              "pii_columns_must_be_tagged": ["email", "name", "ssn", "dob", "phone"],
              "require_column_descriptions": false
            }
        """
        violations = 0
        details = {}
        columns: list = asset.metadata_json.get("columns", []) if asset.metadata_json else []
        pii_keywords = definition.get("pii_columns_must_be_tagged", [])

        if not columns:
            return ComplianceStatus.SKIPPED, None, {"reason": "no column metadata available"}, 0

        flagged = []
        for col in columns:
            col_name = col.get("name", "").lower()
            is_pii_col = any(kw in col_name for kw in pii_keywords)
            is_tagged = col.get("sensitivity") in ("confidential", "restricted")
            if is_pii_col and not is_tagged:
                flagged.append(col_name)
                violations += 1

        details["columns_checked"] = len(columns)
        details["pii_columns_untagged"] = flagged

        score = max(0.0, 1.0 - violations / max(len(columns), 1))
        status = ComplianceStatus.PASS if violations == 0 else ComplianceStatus.FAIL
        return status, round(score, 4), details, violations

    @staticmethod
    def _quality_check(asset: DataAsset, definition: dict):
        """
        Validates statistical quality metrics.
        definition example:
            {
              "max_null_rate": 0.05,
              "min_row_count": 1,
              "require_row_count_populated": true
            }
        """
        violations = 0
        details = {}

        if definition.get("require_row_count_populated") and asset.row_count is None:
            violations += 1
            details["row_count"] = "MISSING — row_count not populated"
        elif asset.row_count is not None:
            min_rows = definition.get("min_row_count", 0)
            if asset.row_count < min_rows:
                violations += 1
                details["row_count"] = f"FAIL — {asset.row_count} rows < minimum {min_rows}"
            else:
                details["row_count"] = f"ok ({asset.row_count} rows)"

        null_rate = asset.metadata_json.get("null_rate") if asset.metadata_json else None
        max_null = definition.get("max_null_rate")
        if max_null is not None:
            if null_rate is None:
                details["null_rate"] = "SKIPPED — no null_rate in metadata"
            elif null_rate > max_null:
                violations += 1
                details["null_rate"] = f"FAIL — {null_rate:.1%} > max {max_null:.1%}"
            else:
                details["null_rate"] = f"ok ({null_rate:.1%})"

        total_checks = 2
        score = max(0.0, 1.0 - violations / total_checks)
        status = ComplianceStatus.PASS if violations == 0 else ComplianceStatus.FAIL
        return status, round(score, 4), details, violations

    # ── Reporting helpers ──────────────────────────────────────────────────

    @staticmethod
    async def get_results_for_asset(db: AsyncSession, asset_id: UUID) -> List[ComplianceResult]:
        q = select(ComplianceResult).where(ComplianceResult.asset_id == asset_id)
        return (await db.execute(q)).scalars().all()

    @staticmethod
    async def compliance_summary(db: AsyncSession) -> dict:
        from app.models.models import DataAsset as DA

        total_assets = (await db.execute(select(func.count()).select_from(DA))).scalar_one()
        scanned = (await db.execute(
            select(func.count()).select_from(DA).where(DA.last_scanned_at.isnot(None))
        )).scalar_one()

        total_results = (await db.execute(select(func.count()).select_from(ComplianceResult))).scalar_one()
        passing = (await db.execute(
            select(func.count()).select_from(ComplianceResult)
            .where(ComplianceResult.status == ComplianceStatus.PASS)
        )).scalar_one()

        from app.models.models import GovernancePolicy as GP
        critical_policies = (await db.execute(
            select(GP.id).where(GP.severity == PolicySeverity.CRITICAL)
        )).scalars().all()

        critical_violations = 0
        if critical_policies:
            critical_violations = (await db.execute(
                select(func.sum(ComplianceResult.violation_count))
                .where(
                    ComplianceResult.policy_id.in_(critical_policies),
                    ComplianceResult.status == ComplianceStatus.FAIL,
                )
            )).scalar_one() or 0

        pii_classified = (await db.execute(
            select(func.count()).select_from(DA)
            .where(DA.contains_pii == True, DA.sensitivity.in_(["confidential", "restricted"]))
        )).scalar_one()

        pii_unclassified = (await db.execute(
            select(func.count()).select_from(DA)
            .where(DA.contains_pii == True, DA.sensitivity.in_(["public", "internal"]))
        )).scalar_one()

        compliance_rate = round(passing / total_results, 4) if total_results else 0.0
        scan_coverage = round(scanned / total_assets, 4) if total_assets else 0.0

        return {
            "total_assets": total_assets,
            "assets_scanned": scanned,
            "overall_compliance_rate": compliance_rate,
            "critical_violations": int(critical_violations),
            "high_violations": 0,
            "pii_assets_classified": pii_classified,
            "pii_assets_unclassified": pii_unclassified,
            "assets_by_sensitivity": {},
            "assets_by_status": {},
            "top_failing_policies": [],
            "scan_coverage_pct": scan_coverage,
        }
