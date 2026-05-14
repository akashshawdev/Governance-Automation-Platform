from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.security import get_current_user_payload, require_role
from app.db.session import get_db
from app.models.models import GovernanceJob
from app.schemas.schemas import JobResponse

router = APIRouter()


@router.get("", response_model=List[JobResponse])
async def list_jobs(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user_payload),
):
    """List recent governance jobs ordered by creation time."""
    q = select(GovernanceJob).order_by(desc(GovernanceJob.created_at)).limit(limit)
    return (await db.execute(q)).scalars().all()


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user_payload),
):
    job = (await db.execute(
        select(GovernanceJob).where(GovernanceJob.id == job_id)
    )).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/trigger/{job_type}", status_code=202)
async def trigger_job(
    job_type: str,
    _: dict = Depends(require_role("admin")),
):
    """Manually trigger a governance automation job."""
    from app.workers.tasks import full_asset_scan, pii_detection_scan, metadata_quality_job

    job_map = {
        "full_scan": full_asset_scan,
        "pii_scan": pii_detection_scan,
        "metadata_quality": metadata_quality_job,
    }
    if job_type not in job_map:
        raise HTTPException(status_code=400, detail=f"Unknown job type. Choose from: {list(job_map.keys())}")

    task = job_map[job_type].apply_async()
    return {"message": f"{job_type} dispatched", "task_id": task.id}
