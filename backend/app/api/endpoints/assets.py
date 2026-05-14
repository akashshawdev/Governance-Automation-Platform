from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user_payload, require_role
from app.db.session import get_db
from app.models.models import AssetStatus, AssetType, SensitivityLevel
from app.schemas.schemas import DataAssetCreate, DataAssetListResponse, DataAssetResponse, DataAssetUpdate
from app.services.asset_service import AssetService

router = APIRouter()


@router.get("", response_model=DataAssetListResponse)
async def list_assets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    source_system: Optional[str] = None,
    sensitivity: Optional[SensitivityLevel] = None,
    contains_pii: Optional[bool] = None,
    status: Optional[AssetStatus] = None,
    domain: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user_payload),
):
    """
    List all data assets with optional filters.
    Supports pagination, search, and filtering by sensitivity, PII flag, domain, and source.
    """
    total, items = await AssetService.list_assets(
        db, page, page_size,
        source_system=source_system,
        sensitivity=sensitivity,
        contains_pii=contains_pii,
        status=status,
        domain=domain,
        search=search,
    )
    return DataAssetListResponse(total=total, page=page, page_size=page_size, items=items)


@router.post("", response_model=DataAssetResponse, status_code=status.HTTP_201_CREATED)
async def create_asset(
    payload: DataAssetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("admin", "analyst")),
):
    """Register a new data asset in the governance inventory."""
    asset = await AssetService.create(db, payload, owner_id=current_user.get("sub"))
    return asset


@router.get("/{asset_id}", response_model=DataAssetResponse)
async def get_asset(
    asset_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user_payload),
):
    """Retrieve a single data asset by ID."""
    asset = await AssetService.get_by_id(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


@router.patch("/{asset_id}", response_model=DataAssetResponse)
async def update_asset(
    asset_id: UUID,
    payload: DataAssetUpdate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin", "analyst")),
):
    """Update metadata fields on an existing data asset."""
    asset = await AssetService.get_by_id(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return await AssetService.update(db, asset, payload)


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_asset(
    asset_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    """Delete a data asset (admin only)."""
    asset = await AssetService.get_by_id(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    await AssetService.delete(db, asset)


@router.post("/{asset_id}/validate-metadata")
async def validate_asset_metadata(
    asset_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user_payload),
):
    """Run metadata completeness validation against governance rules."""
    from app.utils.metadata_validator import default_validator

    asset = await AssetService.get_by_id(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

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
    return {
        "asset_id": str(asset_id),
        "asset_name": asset.name,
        "score": report.score,
        "status": report.overall_status,
        "total_checks": report.total_checks,
        "passed": report.passed,
        "failed": report.failed,
        "results": [
            {
                "check": r.check_name,
                "passed": r.passed,
                "severity": r.severity,
                "message": r.message,
            }
            for r in report.results
        ],
    }
