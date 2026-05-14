from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user_payload, require_role
from app.db.session import get_db
from app.schemas.schemas import ComplianceSummaryResponse
from app.services.compliance_service import ComplianceService

router = APIRouter()


@router.get("/summary", response_model=ComplianceSummaryResponse)
async def governance_summary(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user_payload),
):
    """
    Dashboard KPI summary:
    - Overall compliance rate
    - Critical violations count
    - PII classification coverage
    - Scan coverage %
    """
    return await ComplianceService.compliance_summary(db)


@router.get("/assets-at-risk")
async def assets_at_risk(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin", "auditor")),
):
    """
    Returns assets with critical compliance failures or missing governance metadata.
    Used by the dashboard Risk Register widget.
    """
    from app.models.models import DataAsset, ComplianceResult, ComplianceStatus, GovernancePolicy, PolicySeverity
    from sqlalchemy import select, func

    # Assets with critical policy failures
    critical_policy_ids_q = select(GovernancePolicy.id).where(
        GovernancePolicy.severity == PolicySeverity.CRITICAL,
        GovernancePolicy.is_active == True,
    )
    critical_ids = (await db.execute(critical_policy_ids_q)).scalars().all()

    at_risk = []
    if critical_ids:
        failing_q = (
            select(ComplianceResult.asset_id, func.count(ComplianceResult.id).label("fail_count"))
            .where(
                ComplianceResult.policy_id.in_(critical_ids),
                ComplianceResult.status == ComplianceStatus.FAIL,
            )
            .group_by(ComplianceResult.asset_id)
            .order_by(func.count(ComplianceResult.id).desc())
            .limit(20)
        )
        rows = (await db.execute(failing_q)).all()

        for asset_id, fail_count in rows:
            asset = (await db.execute(
                select(DataAsset).where(DataAsset.id == asset_id)
            )).scalar_one_or_none()
            if asset:
                at_risk.append({
                    "asset_id": str(asset.id),
                    "asset_name": asset.name,
                    "source_system": asset.source_system,
                    "sensitivity": asset.sensitivity.value,
                    "contains_pii": asset.contains_pii,
                    "critical_failures": fail_count,
                    "last_scanned": asset.last_scanned_at.isoformat() if asset.last_scanned_at else None,
                })

    return {"assets_at_risk": len(at_risk), "items": at_risk}
