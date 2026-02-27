"""
RAG Test Harness — Quality Gates API
Manage quality thresholds and check quality gates.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import Evaluation, QualityThreshold
from app.schemas.schemas import (
    QualityGateCheckResponse,
    QualityThresholdCreate,
    QualityThresholdResponse,
    QualityThresholdUpdate,
)
from app.services.quality_gate import QualityGateService

router = APIRouter(prefix="/quality-gates", tags=["Quality Gates"])


@router.get("/thresholds", response_model=list[QualityThresholdResponse])
async def list_thresholds(db: AsyncSession = Depends(get_db)):
    """List all quality thresholds."""
    result = await db.execute(
        select(QualityThreshold).order_by(QualityThreshold.created_at)
    )
    return result.scalars().all()


@router.post("/thresholds", response_model=QualityThresholdResponse, status_code=201)
async def create_threshold(
    payload: QualityThresholdCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new quality threshold."""
    threshold = QualityThreshold(**payload.model_dump())
    db.add(threshold)
    await db.flush()
    await db.refresh(threshold)
    return threshold


@router.patch("/thresholds/{threshold_id}", response_model=QualityThresholdResponse)
async def update_threshold(
    threshold_id: UUID,
    payload: QualityThresholdUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a quality threshold."""
    result = await db.execute(
        select(QualityThreshold).where(QualityThreshold.id == threshold_id)
    )
    threshold = result.scalar_one_or_none()
    if not threshold:
        raise HTTPException(status_code=404, detail="Threshold not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(threshold, key, value)

    await db.flush()
    await db.refresh(threshold)
    return threshold


@router.delete("/thresholds/{threshold_id}", status_code=204)
async def delete_threshold(
    threshold_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a quality threshold."""
    result = await db.execute(
        select(QualityThreshold).where(QualityThreshold.id == threshold_id)
    )
    threshold = result.scalar_one_or_none()
    if not threshold:
        raise HTTPException(status_code=404, detail="Threshold not found")

    await db.delete(threshold)
    await db.flush()


@router.post("/check/{evaluation_id}", response_model=QualityGateCheckResponse)
async def check_quality_gate(
    evaluation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Run quality gate check against a completed evaluation."""
    result = await db.execute(
        select(Evaluation).where(Evaluation.id == evaluation_id)
    )
    evaluation = result.scalar_one_or_none()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")

    gate_service = QualityGateService(db)
    gate_result = await gate_service.check_quality_gate(evaluation)

    return QualityGateCheckResponse(
        evaluation_id=evaluation.id,
        result=gate_result["result"],
        release_blocked=gate_result["release_blocked"],
        details=gate_result["details"],
    )


@router.post("/seed-defaults", status_code=201)
async def seed_default_thresholds(db: AsyncSession = Depends(get_db)):
    """Seed default quality thresholds (if none exist)."""
    gate_service = QualityGateService(db)
    await gate_service.seed_default_thresholds()
    return {"message": "Default thresholds seeded"}
