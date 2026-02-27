"""
RAG Test Harness — Results API
Retrieve evaluation results, case results, and diff views.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.models import CaseResult, Evaluation, TestCase
from app.schemas.schemas import (
    CaseResultListResponse,
    CaseResultResponse,
    DiffViewResponse,
)

router = APIRouter(prefix="/results", tags=["Results"])


@router.get("/evaluations/{evaluation_id}", response_model=CaseResultListResponse)
async def list_case_results(
    evaluation_id: UUID,
    passed: Optional[bool] = None,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Get all case results for an evaluation."""
    # Verify evaluation exists
    ev = await db.execute(select(Evaluation).where(Evaluation.id == evaluation_id))
    if not ev.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Evaluation not found")

    query = select(CaseResult).where(CaseResult.evaluation_id == evaluation_id)

    if passed is not None:
        query = query.where(CaseResult.passed == passed)

    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar()

    query = query.order_by(CaseResult.created_at.desc()).offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    cases = result.scalars().all()

    return CaseResultListResponse(items=cases, total=total)


@router.get("/case/{case_result_id}", response_model=CaseResultResponse)
async def get_case_result(case_result_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a single case result by ID."""
    result = await db.execute(select(CaseResult).where(CaseResult.id == case_result_id))
    case_result = result.scalar_one_or_none()
    if not case_result:
        raise HTTPException(status_code=404, detail="Case result not found")
    return case_result


@router.get("/diff/{case_result_id}", response_model=DiffViewResponse)
async def get_diff_view(case_result_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get diff view for a case result (expected vs actual)."""
    result = await db.execute(
        select(CaseResult)
        .options(selectinload(CaseResult.test_case))
        .where(CaseResult.id == case_result_id)
    )
    case_result = result.scalar_one_or_none()
    if not case_result:
        raise HTTPException(status_code=404, detail="Case result not found")

    tc = case_result.test_case
    return DiffViewResponse(
        test_case_id=tc.id,
        test_case_name=tc.name,
        query=tc.query,
        expected_answer=tc.expected_answer,
        actual_answer=case_result.actual_answer,
        diff_text=case_result.diff_text,
        diff_data=case_result.diff_data,
        passed=case_result.passed,
        failure_reasons=case_result.failure_reasons,
    )


@router.get("/evaluations/{evaluation_id}/failures", response_model=CaseResultListResponse)
async def list_failures(
    evaluation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get only failed case results for an evaluation."""
    query = select(CaseResult).where(
        CaseResult.evaluation_id == evaluation_id,
        CaseResult.passed == False,
    )
    result = await db.execute(query)
    cases = result.scalars().all()
    return CaseResultListResponse(items=cases, total=len(cases))


@router.get("/evaluations/{evaluation_id}/diffs", response_model=list[DiffViewResponse])
async def list_diffs(
    evaluation_id: UUID,
    only_failures: bool = Query(False),
    db: AsyncSession = Depends(get_db),
):
    """Get diff views for all case results in an evaluation."""
    query = (
        select(CaseResult)
        .options(selectinload(CaseResult.test_case))
        .where(CaseResult.evaluation_id == evaluation_id)
    )
    if only_failures:
        query = query.where(CaseResult.passed == False)

    result = await db.execute(query)
    case_results = result.scalars().all()

    diffs = []
    for cr in case_results:
        tc = cr.test_case
        diffs.append(DiffViewResponse(
            test_case_id=tc.id,
            test_case_name=tc.name,
            query=tc.query,
            expected_answer=tc.expected_answer,
            actual_answer=cr.actual_answer,
            diff_text=cr.diff_text,
            diff_data=cr.diff_data,
            passed=cr.passed,
            failure_reasons=cr.failure_reasons,
        ))
    return diffs
