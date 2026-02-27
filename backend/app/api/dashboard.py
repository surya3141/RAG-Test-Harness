"""
RAG Test Harness — Dashboard API
Aggregated stats, trends, and alert management for the dashboard.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import (
    Alert,
    Evaluation,
    EvaluationStatus,
    TestCase,
    TestSet,
    TrendSnapshot,
)
from app.schemas.schemas import (
    AlertListResponse,
    AlertResponse,
    DashboardStats,
    TrendDataPoint,
    TrendResponse,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Get aggregated dashboard statistics."""
    total_test_sets = (await db.execute(
        select(func.count()).select_from(TestSet).where(TestSet.is_active == True)
    )).scalar()

    total_test_cases = (await db.execute(
        select(func.count()).select_from(TestCase).where(TestCase.is_active == True)
    )).scalar()

    total_evaluations = (await db.execute(
        select(func.count()).select_from(Evaluation)
    )).scalar()

    # Recent evaluation stats (last 30 days)
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    recent_evals = await db.execute(
        select(Evaluation).where(
            Evaluation.status == EvaluationStatus.COMPLETED,
            Evaluation.created_at >= thirty_days_ago,
        )
    )
    recent_list = recent_evals.scalars().all()

    recent_pass_rate = None
    recent_overall_score = None
    avg_eval_time = None

    if recent_list:
        total_passed = sum(e.passed_cases for e in recent_list)
        total_cases = sum(e.total_cases for e in recent_list)
        if total_cases > 0:
            recent_pass_rate = total_passed / total_cases

        scores = [e.overall_score for e in recent_list if e.overall_score is not None]
        if scores:
            recent_overall_score = sum(scores) / len(scores)

        durations = [e.duration_seconds for e in recent_list if e.duration_seconds is not None]
        if durations:
            avg_eval_time = sum(durations) / len(durations)

    active_alerts = (await db.execute(
        select(func.count()).select_from(Alert).where(Alert.is_acknowledged == False)
    )).scalar()

    releases_blocked = (await db.execute(
        select(func.count()).select_from(Evaluation).where(Evaluation.release_blocked == True)
    )).scalar()

    return DashboardStats(
        total_test_sets=total_test_sets,
        total_test_cases=total_test_cases,
        total_evaluations=total_evaluations,
        recent_pass_rate=round(recent_pass_rate, 4) if recent_pass_rate else None,
        recent_overall_score=round(recent_overall_score, 4) if recent_overall_score else None,
        active_alerts=active_alerts,
        releases_blocked=releases_blocked,
        avg_evaluation_time=round(avg_eval_time, 2) if avg_eval_time else None,
    )


@router.get("/trends/{test_set_id}", response_model=TrendResponse)
async def get_trends(
    test_set_id: UUID,
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    """Get historical trend data for a test set."""
    ts_result = await db.execute(select(TestSet).where(TestSet.id == test_set_id))
    test_set = ts_result.scalar_one_or_none()
    if not test_set:
        raise HTTPException(status_code=404, detail="Test set not found")

    since = datetime.now(timezone.utc) - timedelta(days=days)
    query = (
        select(TrendSnapshot)
        .where(
            TrendSnapshot.test_set_id == test_set_id,
            TrendSnapshot.snapshot_at >= since,
        )
        .order_by(TrendSnapshot.snapshot_at.asc())
    )
    result = await db.execute(query)
    snapshots = result.scalars().all()

    data_points = [
        TrendDataPoint(
            snapshot_at=s.snapshot_at,
            overall_score=s.overall_score,
            grounding_score=s.grounding_score,
            correctness_score=s.correctness_score,
            relevancy_score=s.relevancy_score,
            hallucination_score=s.hallucination_score,
            faithfulness_score=s.faithfulness_score,
            pass_rate=s.pass_rate,
            total_cases=s.total_cases,
            avg_latency_ms=s.avg_latency_ms,
            model_version=s.model_version,
        )
        for s in snapshots
    ]

    return TrendResponse(
        test_set_id=test_set_id,
        test_set_name=test_set.name,
        data_points=data_points,
    )


@router.get("/alerts", response_model=AlertListResponse)
async def list_alerts(
    acknowledged: Optional[bool] = None,
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List alerts with optional filtering."""
    query = select(Alert)
    if acknowledged is not None:
        query = query.where(Alert.is_acknowledged == acknowledged)

    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar()

    query = query.order_by(Alert.created_at.desc()).limit(limit)
    result = await db.execute(query)
    alerts = result.scalars().all()

    return AlertListResponse(items=alerts, total=total)


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: UUID, db: AsyncSession = Depends(get_db)):
    """Acknowledge an alert."""
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.is_acknowledged = True
    await db.flush()
    return {"message": "Alert acknowledged"}
