"""
RAG Test Harness — Evaluations API
Trigger evaluations, check status, and list evaluation runs.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.models import (
    CaseResult,
    Evaluation,
    EvaluationStatus,
    TestCase,
    TestSet,
)
from app.schemas.schemas import (
    EvaluationCreate,
    EvaluationListResponse,
    EvaluationResponse,
    EvaluationSummary,
)

router = APIRouter(prefix="/evaluations", tags=["Evaluations"])


@router.get("", response_model=EvaluationListResponse)
async def list_evaluations(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    test_set_id: Optional[UUID] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List evaluations with optional filters."""
    query = select(Evaluation)

    if test_set_id:
        query = query.where(Evaluation.test_set_id == test_set_id)
    if status:
        query = query.where(Evaluation.status == EvaluationStatus(status))

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()

    query = query.order_by(Evaluation.created_at.desc()).offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    evaluations = result.scalars().all()

    return EvaluationListResponse(items=evaluations, total=total, page=page, size=size)


@router.post("", response_model=EvaluationResponse, status_code=201)
async def trigger_evaluation(
    payload: EvaluationCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger a new evaluation run.
    This creates the evaluation record and dispatches the evaluation task
    to Celery for async processing.
    """
    # Verify test set exists and has active cases
    ts_result = await db.execute(select(TestSet).where(TestSet.id == payload.test_set_id))
    test_set = ts_result.scalar_one_or_none()
    if not test_set:
        raise HTTPException(status_code=404, detail="Test set not found")

    case_count_q = select(func.count()).where(
        TestCase.test_set_id == payload.test_set_id,
        TestCase.is_active == True,
    )
    case_count = (await db.execute(case_count_q)).scalar()
    if case_count == 0:
        raise HTTPException(status_code=400, detail="Test set has no active test cases")

    evaluation = Evaluation(
        test_set_id=payload.test_set_id,
        name=payload.name or f"Evaluation: {test_set.name} v{test_set.version}",
        status=EvaluationStatus.PENDING,
        rag_config=payload.rag_config or test_set.rag_config,
        model_version=payload.model_version,
        total_cases=case_count,
        ci_pipeline_id=payload.ci_pipeline_id,
        ci_commit_sha=payload.ci_commit_sha,
        ci_branch=payload.ci_branch,
    )
    db.add(evaluation)
    await db.flush()
    await db.refresh(evaluation)

    # Dispatch Celery task
    from app.celery_app.tasks import run_evaluation_task
    run_evaluation_task.delay(str(evaluation.id))

    return evaluation


@router.get("/recent", response_model=list[EvaluationSummary])
async def get_recent_evaluations(
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """Get recent evaluation summaries for the dashboard."""
    query = (
        select(Evaluation)
        .options(selectinload(Evaluation.test_set))
        .order_by(Evaluation.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    evaluations = result.scalars().all()

    summaries = []
    for ev in evaluations:
        pass_rate = None
        if ev.total_cases > 0:
            pass_rate = ev.passed_cases / ev.total_cases

        summaries.append(EvaluationSummary(
            id=ev.id,
            test_set_name=ev.test_set.name if ev.test_set else "Unknown",
            status=ev.status.value,
            overall_score=ev.overall_score,
            pass_rate=pass_rate,
            quality_gate_result=ev.quality_gate_result.value if ev.quality_gate_result else None,
            duration_seconds=ev.duration_seconds,
            created_at=ev.created_at,
        ))

    return summaries


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
async def get_evaluation(evaluation_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a single evaluation by ID."""
    result = await db.execute(select(Evaluation).where(Evaluation.id == evaluation_id))
    evaluation = result.scalar_one_or_none()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return evaluation


@router.post("/{evaluation_id}/cancel", response_model=EvaluationResponse)
async def cancel_evaluation(evaluation_id: UUID, db: AsyncSession = Depends(get_db)):
    """Cancel a pending or running evaluation."""
    result = await db.execute(select(Evaluation).where(Evaluation.id == evaluation_id))
    evaluation = result.scalar_one_or_none()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    if evaluation.status not in (EvaluationStatus.PENDING, EvaluationStatus.RUNNING):
        raise HTTPException(status_code=400, detail="Only pending/running evaluations can be cancelled")

    evaluation.status = EvaluationStatus.CANCELLED
    await db.flush()
    await db.refresh(evaluation)
    return evaluation
