from typing import List, Optional
from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.models import DataAsset, AssetStatus, SensitivityLevel
from app.schemas.schemas import DataAssetCreate, DataAssetUpdate


class AssetService:

    @staticmethod
    async def create(db: AsyncSession, payload: DataAssetCreate, owner_id: Optional[UUID] = None) -> DataAsset:
        asset = DataAsset(**payload.model_dump(), owner_id=owner_id)
        db.add(asset)
        await db.flush()
        await db.refresh(asset)
        return asset

    @staticmethod
    async def get_by_id(db: AsyncSession, asset_id: UUID) -> Optional[DataAsset]:
        result = await db.execute(select(DataAsset).where(DataAsset.id == asset_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def list_assets(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        source_system: Optional[str] = None,
        sensitivity: Optional[SensitivityLevel] = None,
        contains_pii: Optional[bool] = None,
        status: Optional[AssetStatus] = None,
        domain: Optional[str] = None,
        search: Optional[str] = None,
    ):
        filters = []
        if source_system:
            filters.append(DataAsset.source_system == source_system)
        if sensitivity:
            filters.append(DataAsset.sensitivity == sensitivity)
        if contains_pii is not None:
            filters.append(DataAsset.contains_pii == contains_pii)
        if status:
            filters.append(DataAsset.status == status)
        if domain:
            filters.append(DataAsset.domain == domain)
        if search:
            filters.append(DataAsset.name.ilike(f"%{search}%"))

        base_q = select(DataAsset)
        if filters:
            base_q = base_q.where(and_(*filters))

        count_q = select(func.count()).select_from(base_q.subquery())
        total = (await db.execute(count_q)).scalar_one()

        items_q = base_q.offset((page - 1) * page_size).limit(page_size)
        items = (await db.execute(items_q)).scalars().all()

        return total, list(items)

    @staticmethod
    async def update(db: AsyncSession, asset: DataAsset, payload: DataAssetUpdate) -> DataAsset:
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(asset, field, value)
        asset.updated_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(asset)
        return asset

    @staticmethod
    async def delete(db: AsyncSession, asset: DataAsset) -> None:
        await db.delete(asset)

    @staticmethod
    async def mark_scanned(db: AsyncSession, asset: DataAsset) -> None:
        asset.last_scanned_at = datetime.now(timezone.utc)
        await db.flush()
