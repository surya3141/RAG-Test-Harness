"""
RAG Test Harness — Test Cases API
CRUD operations for individual test cases within test sets.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import TestCase, TestSet
from app.schemas.schemas import (
    TestCaseBulkCreate,
    TestCaseCreate,
    TestCaseListResponse,
    TestCaseResponse,
    TestCaseUpdate,
)

router = APIRouter(prefix="/test-sets/{test_set_id}/test-cases", tags=["Test Cases"])


@router.get("", response_model=TestCaseListResponse)
async def list_test_cases(
    test_set_id: UUID,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
):
    """List all test cases in a test set."""
    # Verify test set exists
    ts = await db.execute(select(TestSet).where(TestSet.id == test_set_id))
    if not ts.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Test set not found")

    query = select(TestCase).where(TestCase.test_set_id == test_set_id)

    if search:
        query = query.where(
            TestCase.name.ilike(f"%{search}%") | TestCase.query.ilike(f"%{search}%")
        )
    if is_active is not None:
        query = query.where(TestCase.is_active == is_active)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()

    query = query.order_by(TestCase.created_at.desc()).offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    cases = result.scalars().all()

    return TestCaseListResponse(items=cases, total=total, page=page, size=size)


@router.post("", response_model=TestCaseResponse, status_code=201)
async def create_test_case(
    test_set_id: UUID,
    payload: TestCaseCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new test case in a test set."""
    ts = await db.execute(select(TestSet).where(TestSet.id == test_set_id))
    if not ts.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Test set not found")

    test_case = TestCase(test_set_id=test_set_id, **payload.model_dump(by_alias=False))
    db.add(test_case)
    await db.flush()
    await db.refresh(test_case)
    return test_case


@router.post("/bulk", response_model=list[TestCaseResponse], status_code=201)
async def bulk_create_test_cases(
    test_set_id: UUID,
    payload: TestCaseBulkCreate,
    db: AsyncSession = Depends(get_db),
):
    """Bulk-create multiple test cases in a test set."""
    ts = await db.execute(select(TestSet).where(TestSet.id == test_set_id))
    if not ts.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Test set not found")

    cases = []
    for tc_data in payload.test_cases:
        test_case = TestCase(test_set_id=test_set_id, **tc_data.model_dump(by_alias=False))
        db.add(test_case)
        cases.append(test_case)

    await db.flush()
    for case in cases:
        await db.refresh(case)

    return cases


@router.get("/{test_case_id}", response_model=TestCaseResponse)
async def get_test_case(
    test_set_id: UUID,
    test_case_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a single test case."""
    result = await db.execute(
        select(TestCase).where(
            TestCase.id == test_case_id,
            TestCase.test_set_id == test_set_id,
        )
    )
    test_case = result.scalar_one_or_none()
    if not test_case:
        raise HTTPException(status_code=404, detail="Test case not found")
    return test_case


@router.patch("/{test_case_id}", response_model=TestCaseResponse)
async def update_test_case(
    test_set_id: UUID,
    test_case_id: UUID,
    payload: TestCaseUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update an existing test case."""
    result = await db.execute(
        select(TestCase).where(
            TestCase.id == test_case_id,
            TestCase.test_set_id == test_set_id,
        )
    )
    test_case = result.scalar_one_or_none()
    if not test_case:
        raise HTTPException(status_code=404, detail="Test case not found")

    for key, value in payload.model_dump(exclude_unset=True, by_alias=False).items():
        setattr(test_case, key, value)

    await db.flush()
    await db.refresh(test_case)
    return test_case


@router.delete("/{test_case_id}", status_code=204)
async def delete_test_case(
    test_set_id: UUID,
    test_case_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a test case."""
    result = await db.execute(
        select(TestCase).where(
            TestCase.id == test_case_id,
            TestCase.test_set_id == test_set_id,
        )
    )
    test_case = result.scalar_one_or_none()
    if not test_case:
        raise HTTPException(status_code=404, detail="Test case not found")

    await db.delete(test_case)
    await db.flush()
