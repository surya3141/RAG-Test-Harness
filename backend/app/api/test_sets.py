"""
RAG Test Harness — Test Sets API
CRUD operations for test set management.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.models import TestCase, TestSet
from app.schemas.schemas import (
    TestSetCreate,
    TestSetListResponse,
    TestSetResponse,
    TestSetUpdate,
)

router = APIRouter(prefix="/test-sets", tags=["Test Sets"])


@router.get("", response_model=TestSetListResponse)
async def list_test_sets(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
):
    """List all test sets with pagination and filtering."""
    query = select(TestSet)

    if search:
        query = query.where(TestSet.name.ilike(f"%{search}%"))
    if is_active is not None:
        query = query.where(TestSet.is_active == is_active)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()

    # Paginate
    query = query.order_by(TestSet.created_at.desc()).offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    test_sets = result.scalars().all()

    # Enrich with case counts
    items = []
    for ts in test_sets:
        count_q = select(func.count()).where(TestCase.test_set_id == ts.id)
        case_count = (await db.execute(count_q)).scalar()
        items.append(TestSetResponse(
            **{c.name: getattr(ts, c.name) for c in ts.__table__.columns},
            test_case_count=case_count,
        ))

    return TestSetListResponse(items=items, total=total, page=page, size=size)


@router.post("", response_model=TestSetResponse, status_code=201)
async def create_test_set(
    payload: TestSetCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new test set."""
    test_set = TestSet(**payload.model_dump())
    db.add(test_set)
    await db.flush()
    await db.refresh(test_set)
    return TestSetResponse(
        **{c.name: getattr(test_set, c.name) for c in test_set.__table__.columns},
        test_case_count=0,
    )


@router.get("/{test_set_id}", response_model=TestSetResponse)
async def get_test_set(test_set_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a single test set by ID."""
    result = await db.execute(select(TestSet).where(TestSet.id == test_set_id))
    test_set = result.scalar_one_or_none()
    if not test_set:
        raise HTTPException(status_code=404, detail="Test set not found")

    count_q = select(func.count()).where(TestCase.test_set_id == test_set.id)
    case_count = (await db.execute(count_q)).scalar()

    return TestSetResponse(
        **{c.name: getattr(test_set, c.name) for c in test_set.__table__.columns},
        test_case_count=case_count,
    )


@router.patch("/{test_set_id}", response_model=TestSetResponse)
async def update_test_set(
    test_set_id: UUID,
    payload: TestSetUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update an existing test set."""
    result = await db.execute(select(TestSet).where(TestSet.id == test_set_id))
    test_set = result.scalar_one_or_none()
    if not test_set:
        raise HTTPException(status_code=404, detail="Test set not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(test_set, key, value)

    await db.flush()
    await db.refresh(test_set)

    count_q = select(func.count()).where(TestCase.test_set_id == test_set.id)
    case_count = (await db.execute(count_q)).scalar()

    return TestSetResponse(
        **{c.name: getattr(test_set, c.name) for c in test_set.__table__.columns},
        test_case_count=case_count,
    )


@router.delete("/{test_set_id}", status_code=204)
async def delete_test_set(test_set_id: UUID, db: AsyncSession = Depends(get_db)):
    """Delete a test set and all its test cases."""
    result = await db.execute(select(TestSet).where(TestSet.id == test_set_id))
    test_set = result.scalar_one_or_none()
    if not test_set:
        raise HTTPException(status_code=404, detail="Test set not found")

    await db.delete(test_set)
    await db.flush()
