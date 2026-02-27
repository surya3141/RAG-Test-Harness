"""
RAG Test Harness — Quality Gate Service
Checks evaluation results against configurable thresholds
and determines whether to block releases.
"""

from typing import Any
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.models import (
    Alert,
    AlertSeverity,
    Evaluation,
    EvaluationStatus,
    MetricType,
    QualityGateResult,
    QualityThreshold,
)

logger = structlog.get_logger()
settings = get_settings()


class QualityGateService:
    """
    Evaluates whether an evaluation pass meets the configured quality thresholds.
    Can block releases when quality drops below acceptable levels.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def check_quality_gate(self, evaluation: Evaluation) -> dict[str, Any]:
        """
        Run quality gate checks against an evaluation's scores.

        Returns:
            {
                "result": "passed" | "failed" | "warning",
                "release_blocked": bool,
                "details": [{"metric": ..., "score": ..., "threshold": ..., "passed": bool}],
            }
        """
        # Fetch active thresholds
        stmt = select(QualityThreshold).where(QualityThreshold.is_active == True)
        result = await self.db.execute(stmt)
        thresholds = result.scalars().all()

        if not thresholds:
            logger.info("No quality thresholds configured, skipping gate")
            return {
                "result": QualityGateResult.SKIPPED.value,
                "release_blocked": False,
                "details": [],
            }

        details = []
        has_blocking_failure = False
        has_warning = False

        # Map metric types to evaluation scores
        score_map = {
            MetricType.GROUNDING: evaluation.grounding_score,
            MetricType.CORRECTNESS: evaluation.correctness_score,
            MetricType.RELEVANCY: evaluation.relevancy_score,
            MetricType.HALLUCINATION: evaluation.hallucination_score,
            MetricType.FAITHFULNESS: evaluation.faithfulness_score,
        }

        for threshold in thresholds:
            score = score_map.get(threshold.metric_type)
            if score is None:
                details.append({
                    "metric": threshold.metric_type.value,
                    "name": threshold.name,
                    "score": None,
                    "min_threshold": threshold.min_threshold,
                    "max_threshold": threshold.max_threshold,
                    "passed": True,
                    "skipped": True,
                    "is_blocking": threshold.is_blocking,
                })
                continue

            # For hallucination, lower is better → check max_threshold
            if threshold.metric_type == MetricType.HALLUCINATION:
                max_thresh = threshold.max_threshold or threshold.min_threshold
                passed = score <= max_thresh
            else:
                passed = score >= threshold.min_threshold

            detail = {
                "metric": threshold.metric_type.value,
                "name": threshold.name,
                "score": round(score, 4),
                "min_threshold": threshold.min_threshold,
                "max_threshold": threshold.max_threshold,
                "passed": passed,
                "skipped": False,
                "is_blocking": threshold.is_blocking,
            }
            details.append(detail)

            if not passed:
                if threshold.is_blocking:
                    has_blocking_failure = True
                else:
                    has_warning = True

                # Create alert
                severity = AlertSeverity.CRITICAL if threshold.is_blocking else AlertSeverity.WARNING
                alert = Alert(
                    evaluation_id=evaluation.id,
                    severity=severity,
                    title=f"Quality gate {'FAILED' if threshold.is_blocking else 'WARNING'}: {threshold.name}",
                    message=(
                        f"Metric {threshold.metric_type.value} scored {score:.4f}, "
                        f"{'above' if threshold.metric_type == MetricType.HALLUCINATION else 'below'} "
                        f"threshold {threshold.min_threshold}"
                    ),
                    metric_type=threshold.metric_type,
                    metric_value=score,
                    threshold_value=threshold.min_threshold,
                )
                self.db.add(alert)

        # Determine overall result
        if has_blocking_failure:
            gate_result = QualityGateResult.FAILED.value
            release_blocked = settings.quality_gate_block_on_failure
        elif has_warning:
            gate_result = QualityGateResult.WARNING.value
            release_blocked = False
        else:
            gate_result = QualityGateResult.PASSED.value
            release_blocked = False

        # Update evaluation
        evaluation.quality_gate_result = gate_result
        evaluation.quality_gate_details = {"details": details}
        evaluation.release_blocked = release_blocked

        await self.db.flush()

        logger.info(
            "Quality gate check completed",
            evaluation_id=str(evaluation.id),
            result=gate_result,
            release_blocked=release_blocked,
        )

        return {
            "result": gate_result,
            "release_blocked": release_blocked,
            "details": details,
        }

    async def seed_default_thresholds(self):
        """Seed default quality thresholds if none exist."""
        stmt = select(QualityThreshold)
        result = await self.db.execute(stmt)
        existing = result.scalars().all()

        if existing:
            return

        defaults = [
            QualityThreshold(
                name="Grounding Score",
                metric_type=MetricType.GROUNDING,
                min_threshold=settings.eval_grounding_threshold,
                is_blocking=True,
            ),
            QualityThreshold(
                name="Correctness Score",
                metric_type=MetricType.CORRECTNESS,
                min_threshold=settings.eval_correctness_threshold,
                is_blocking=True,
            ),
            QualityThreshold(
                name="Hallucination Risk",
                metric_type=MetricType.HALLUCINATION,
                min_threshold=0.0,
                max_threshold=settings.eval_hallucination_threshold,
                is_blocking=True,
            ),
            QualityThreshold(
                name="Relevancy Score",
                metric_type=MetricType.RELEVANCY,
                min_threshold=settings.eval_relevancy_threshold,
                is_blocking=False,
            ),
            QualityThreshold(
                name="Faithfulness Score",
                metric_type=MetricType.FAITHFULNESS,
                min_threshold=settings.eval_grounding_threshold,
                is_blocking=False,
            ),
        ]
        for t in defaults:
            self.db.add(t)
        await self.db.flush()
        logger.info("Default quality thresholds seeded", count=len(defaults))
