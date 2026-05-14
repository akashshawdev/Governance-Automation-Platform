from typing import List
from uuid import UUID

import yaml
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.security import get_current_user_payload, require_role
from app.db.session import get_db
from app.models.models import GovernancePolicy
from app.schemas.schemas import PolicyCreate, PolicyResponse

router = APIRouter()


@router.get("", response_model=List[PolicyResponse])
async def list_policies(
    active_only: bool = True,
    category: str = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user_payload),
):
    """List all governance policies. Filter by active status or category."""
    q = select(GovernancePolicy)
    if active_only:
        q = q.where(GovernancePolicy.is_active == True)
    if category:
        q = q.where(GovernancePolicy.category == category)
    return (await db.execute(q)).scalars().all()


@router.post("", response_model=PolicyResponse, status_code=status.HTTP_201_CREATED)
async def create_policy(
    payload: PolicyCreate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    """Create a new governance policy (admin only)."""
    policy = GovernancePolicy(**payload.model_dump())
    db.add(policy)
    await db.flush()
    await db.refresh(policy)
    return policy


@router.get("/{policy_id}", response_model=PolicyResponse)
async def get_policy(
    policy_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user_payload),
):
    policy = (await db.execute(
        select(GovernancePolicy).where(GovernancePolicy.id == policy_id)
    )).scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return policy


@router.patch("/{policy_id}/toggle", response_model=PolicyResponse)
async def toggle_policy(
    policy_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    """Enable or disable a governance policy."""
    policy = (await db.execute(
        select(GovernancePolicy).where(GovernancePolicy.id == policy_id)
    )).scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    policy.is_active = not policy.is_active
    await db.flush()
    await db.refresh(policy)
    return policy
