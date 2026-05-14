"""
Celery Task Definitions
========================
Three governance automation jobs run by Celery workers.
Each task uses a synchronous SQLAlchemy session (not async) since
Celery workers run in a standard sync context.
"""
import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from celery import Task
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker, Session

from app.core.config import settings
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

# Synchronous engine for use inside Celery tasks
sync_engine = create_engine(settings.SYNC_DATABASE_URL, pool_pre_ping=True)
SyncSession = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)


def get_sync_db() -> Session:
    return SyncSession()


# ── Job 1: Full Asset Scan ─────────────────────────────────────────────────

@celery_app.task(bind=True, name="app.workers.tasks.full_asset_scan",
                 max_retries=3, default_retry_delay=60)
def full_asset_scan(self: Task, triggered_by: str = "manual") -> dict:
    """
    Runs ALL active governance policies against ALL active data assets.
    Scheduled nightly; also callable on-demand via API.
    """
    from app.models.models import DataAsset, GovernancePolicy, GovernanceJob, JobStatus, AssetStatus
    from app.services.compliance_service import ComplianceService

    db = get_sync_db()
    job_record = None
    try:
        # Record job start
        job_record = GovernanceJob(
            celery_task_id=self.request.id,
            job_type="full_scan",
            status=JobStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
            parameters={"triggered_by": triggered_by},
        )
        db.add(job_record)
        db.commit()

        assets = db.execute(
            select(DataAsset).where(DataAsset.status == AssetStatus.ACTIVE)
        ).scalars().all()

        policies = db.execute(
            select(GovernancePolicy).where(GovernancePolicy.is_active == True)
        ).scalars().all()

        if not policies:
            logger.warning("full_asset_scan: no active policies found")
            _complete_job(db, job_record, JobStatus.SUCCESS,
                          {"message": "No active policies"})
            return {"status": "skipped", "reason": "no_policies"}

        total_violations = 0
        assets_scanned = 0

        for asset in assets:
            from app.models.models import ComplianceResult, ComplianceStatus
            from app.services.compliance_service import ComplianceService as CS

            # Filter policies applicable to this asset type / domain
            applicable = [
                p for p in policies
                if (not p.applies_to_types or asset.asset_type.value in p.applies_to_types)
                and (not p.applies_to_domains or asset.domain in p.applies_to_domains or not asset.domain)
            ]

            for policy in applicable:
                status, score, details, violations = CS._evaluate(asset, policy)
                result = ComplianceResult(
                    asset_id=asset.id,
                    policy_id=policy.id,
                    job_id=self.request.id,
                    status=status,
                    score=score,
                    details=details,
                    violation_count=violations,
                )
                db.add(result)
                total_violations += violations

            asset.last_scanned_at = datetime.now(timezone.utc)
            assets_scanned += 1

        db.commit()

        summary = {
            "assets_scanned": assets_scanned,
            "policies_evaluated": len(policies),
            "total_violations": total_violations,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
        _complete_job(db, job_record, JobStatus.SUCCESS, summary)
        logger.info(f"full_asset_scan complete: {assets_scanned} assets, {total_violations} violations")
        return summary

    except Exception as exc:
        logger.exception("full_asset_scan failed")
        if job_record:
            _complete_job(db, job_record, JobStatus.FAILED, {}, str(exc))
        raise self.retry(exc=exc)
    finally:
        db.close()


# ── Job 2: PII Detection Scan ──────────────────────────────────────────────

@celery_app.task(bind=True, name="app.workers.tasks.pii_detection_scan",
                 max_retries=2, default_retry_delay=30)
def pii_detection_scan(self: Task, asset_id: Optional[str] = None) -> dict:
    """
    Runs the PII classifier over column metadata for one or all assets.
    Updates asset.contains_pii and recommended sensitivity labels.
    """
    from app.models.models import DataAsset, GovernanceJob, JobStatus, AssetStatus, SensitivityLevel
    from app.utils.pii_classifier import classifier

    db = get_sync_db()
    job_record = None
    try:
        job_record = GovernanceJob(
            celery_task_id=self.request.id,
            job_type="pii_scan",
            status=JobStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
            parameters={"asset_id": asset_id},
        )
        db.add(job_record)
        db.commit()

        query = select(DataAsset).where(DataAsset.status == AssetStatus.ACTIVE)
        if asset_id:
            query = query.where(DataAsset.id == UUID(asset_id))

        assets = db.execute(query).scalars().all()

        updated = 0
        pii_found = 0

        for asset in assets:
            columns = []
            if asset.metadata_json:
                columns = asset.metadata_json.get("columns", [])

            if not columns:
                continue

            result = classifier.classify_asset(asset.name, columns)

            old_pii = asset.contains_pii
            asset.contains_pii = result.contains_pii

            if result.contains_pii:
                # Escalate sensitivity if under-classified
                current = asset.sensitivity.value if asset.sensitivity else "internal"
                recommended = result.recommended_asset_sensitivity
                sensitivity_rank = {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}
                if sensitivity_rank.get(recommended, 0) > sensitivity_rank.get(current, 0):
                    asset.sensitivity = SensitivityLevel(recommended)

                # Write PII column annotations back to metadata
                if asset.metadata_json is None:
                    asset.metadata_json = {}
                asset.metadata_json["pii_columns"] = result.pii_column_names
                asset.metadata_json["pii_scan_at"] = datetime.now(timezone.utc).isoformat()
                pii_found += 1

            updated += 1

        db.commit()

        summary = {
            "assets_scanned": updated,
            "pii_assets_detected": pii_found,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
        _complete_job(db, job_record, JobStatus.SUCCESS, summary)
        logger.info(f"pii_detection_scan: {pii_found}/{updated} assets contain PII")
        return summary

    except Exception as exc:
        logger.exception("pii_detection_scan failed")
        if job_record:
            _complete_job(db, job_record, JobStatus.FAILED, {}, str(exc))
        raise self.retry(exc=exc)
    finally:
        db.close()


# ── Job 3: Metadata Quality Check ─────────────────────────────────────────

@celery_app.task(bind=True, name="app.workers.tasks.metadata_quality_job",
                 max_retries=2, default_retry_delay=60)
def metadata_quality_job(self: Task) -> dict:
    """
    Validates metadata completeness on all active assets using MetadataValidator.
    Produces a structured quality report and flags critical gaps.
    """
    from app.models.models import DataAsset, GovernanceJob, JobStatus, AssetStatus
    from app.utils.metadata_validator import default_validator

    db = get_sync_db()
    job_record = None
    try:
        job_record = GovernanceJob(
            celery_task_id=self.request.id,
            job_type="metadata_quality",
            status=JobStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
            parameters={},
        )
        db.add(job_record)
        db.commit()

        assets = db.execute(
            select(DataAsset).where(DataAsset.status == AssetStatus.ACTIVE)
        ).scalars().all()

        total = len(assets)
        passed = 0
        critical_failures = []
        aggregate_score = 0.0

        for asset in assets:
            asset_dict = {
                "name": asset.name,
                "description": asset.description,
                "steward_email": asset.steward_email,
                "domain": asset.domain,
                "sensitivity": asset.sensitivity.value if asset.sensitivity else None,
                "contains_pii": asset.contains_pii,
                "gdpr_basis": asset.gdpr_basis,
                "row_count": asset.row_count,
                "column_count": asset.column_count,
                "tags": asset.tags or [],
            }
            report = default_validator.validate(asset_dict)
            aggregate_score += report.score

            if report.overall_status == "pass":
                passed += 1
            elif report.overall_status == "fail":
                critical_failures.append({
                    "asset_id": str(asset.id),
                    "asset_name": asset.name,
                    "score": report.score,
                    "critical_checks_failed": [
                        r.check_name for r in report.results
                        if not r.passed and r.severity == "critical"
                    ],
                })

        avg_score = round(aggregate_score / total, 4) if total else 1.0

        summary = {
            "assets_evaluated": total,
            "assets_passed": passed,
            "assets_failed": total - passed,
            "average_metadata_score": avg_score,
            "critical_failure_count": len(critical_failures),
            "critical_failures_sample": critical_failures[:10],
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
        _complete_job(db, job_record, JobStatus.SUCCESS, summary)
        logger.info(f"metadata_quality_job: avg score {avg_score}, {len(critical_failures)} critical failures")
        return summary

    except Exception as exc:
        logger.exception("metadata_quality_job failed")
        if job_record:
            _complete_job(db, job_record, JobStatus.FAILED, {}, str(exc))
        raise self.retry(exc=exc)
    finally:
        db.close()


# ── Helpers ────────────────────────────────────────────────────────────────

def _complete_job(db, job, status, summary: dict, error: str = None):
    from app.models.models import JobStatus as JS
    job.status = status
    job.result_summary = summary
    job.error_message = error
    job.completed_at = datetime.now(timezone.utc)
    db.commit()
