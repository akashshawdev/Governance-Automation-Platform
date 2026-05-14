from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.security import get_current_user_payload, require_role
from app.db.session import get_db
from app.models.models import GovernancePolicy, ComplianceResult
from app.schemas.schemas import ComplianceScanRequest, ComplianceResultResponse
from app.services.asset_service import AssetService
from app.services.compliance_service import ComplianceService

router = APIRouter()


@router.post("/scan/{asset_id}", status_code=status.HTTP_202_ACCEPTED)
async def trigger_compliance_scan(
    asset_id: UUID,
    payload: ComplianceScanRequest = ComplianceScanRequest(),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("admin", "analyst")),
):
    """
    Trigger a compliance scan for a data asset.
    - async_mode=True  → dispatches a Celery task, returns job_id immediately
    - async_mode=False → runs synchronously and returns results inline
    """
    asset = await AssetService.get_by_id(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    # Resolve policies to evaluate
    if payload.policy_ids:
        q = select(GovernancePolicy).where(
            GovernancePolicy.id.in_(payload.policy_ids),
            GovernancePolicy.is_active == True,
        )
    else:
        q = select(GovernancePolicy).where(GovernancePolicy.is_active == True)

    policies = (await db.execute(q)).scalars().all()
    if not policies:
        raise HTTPException(status_code=404, detail="No matching active policies found")

    if payload.async_mode:
        from app.workers.tasks import full_asset_scan
        task = full_asset_scan.apply_async(
            kwargs={"triggered_by": str(current_user.get("sub", "api"))},
        )
        return {
            "message": "Compliance scan dispatched",
            "job_id": task.id,
            "asset_id": str(asset_id),
            "policies_to_evaluate": len(policies),
        }

    # Synchronous mode
    results = await ComplianceService.run_scan(db, asset, list(policies))
    await AssetService.mark_scanned(db, asset)

    return {
        "asset_id": str(asset_id),
        "policies_evaluated": len(results),
        "results": [
            {
                "policy_id": str(r.policy_id),
                "status": r.status.value,
                "score": r.score,
                "violation_count": r.violation_count,
                "details": r.details,
            }
            for r in results
        ],
    }


@router.get("/results/{asset_id}", response_model=List[ComplianceResultResponse])
async def get_compliance_results(
    asset_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user_payload),
):
    """Retrieve all compliance check results for a data asset (audit trail)."""
    asset = await AssetService.get_by_id(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return await ComplianceService.get_results_for_asset(db, asset_id)


@router.get("/pii-report")
async def pii_classification_report(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin", "auditor")),
):
    """
    Returns a GDPR-focused PII asset report: which assets contain PII,
    their classification status, and any assets missing lawful basis.
    """
    from app.models.models import DataAsset
    from sqlalchemy import func

    all_pii = (await db.execute(
        select(DataAsset).where(DataAsset.contains_pii == True)
    )).scalars().all()

    missing_basis = [a for a in all_pii if not a.gdpr_basis]
    unclassified = [a for a in all_pii if a.sensitivity.value in ("public", "internal")]

    return {
        "total_pii_assets": len(all_pii),
        "assets_missing_gdpr_basis": len(missing_basis),
        "assets_under_classified": len(unclassified),
        "pii_assets": [
            {
                "id": str(a.id),
                "name": a.name,
                "sensitivity": a.sensitivity.value,
                "gdpr_basis": a.gdpr_basis,
                "steward_email": a.steward_email,
                "missing_basis": not a.gdpr_basis,
                "under_classified": a.sensitivity.value in ("public", "internal"),
            }
            for a in all_pii
        ],
    }
