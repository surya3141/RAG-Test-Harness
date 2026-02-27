"""
RAG Test Harness — Celery Tasks
Async evaluation execution pipeline.
"""

import asyncio
import time
from datetime import datetime, timezone
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.celery_app import celery_app
from app.config import get_settings
from app.database import async_session_factory
from app.models.models import (
    CaseResult,
    Evaluation,
    EvaluationStatus,
    TestCase,
    TrendSnapshot,
)
from app.services.diff_engine import DiffEngine
from app.services.evaluator import get_evaluator
from app.services.notifications import manager as notification_manager
from app.services.quality_gate import QualityGateService
from app.services.rag_chain import get_rag_chain

logger = structlog.get_logger()
settings = get_settings()


async def _run_evaluation(evaluation_id: str):
    """
    Core evaluation logic: runs each test case through the RAG pipeline,
    evaluates quality metrics, computes diffs, and updates the evaluation.
    """
    async with async_session_factory() as db:
        try:
            # Load evaluation
            result = await db.execute(
                select(Evaluation).where(Evaluation.id == UUID(evaluation_id))
            )
            evaluation = result.scalar_one_or_none()
            if not evaluation:
                logger.error("Evaluation not found", id=evaluation_id)
                return

            # Mark as running
            evaluation.status = EvaluationStatus.RUNNING
            evaluation.started_at = datetime.now(timezone.utc)
            await db.commit()

            # Notify clients
            await notification_manager.publish("notifications", {
                "type": "evaluation_started",
                "evaluation_id": evaluation_id,
                "status": "running",
            })

            # Load active test cases
            cases_result = await db.execute(
                select(TestCase).where(
                    TestCase.test_set_id == evaluation.test_set_id,
                    TestCase.is_active == True,
                )
            )
            test_cases = cases_result.scalars().all()

            # Initialize services
            rag_chain = get_rag_chain(evaluation.rag_config)
            evaluator = get_evaluator("deepeval")
            diff_engine = DiffEngine()

            passed_count = 0
            failed_count = 0
            error_count = 0
            all_scores = {
                "grounding": [],
                "correctness": [],
                "relevancy": [],
                "hallucination": [],
                "faithfulness": [],
            }
            total_latency = 0.0

            # Process each test case
            for tc in test_cases:
                try:
                    # Run RAG query
                    rag_result = await rag_chain.run_query(tc.query)

                    if "error" in rag_result:
                        # RAG query failed
                        case_result = CaseResult(
                            evaluation_id=evaluation.id,
                            test_case_id=tc.id,
                            actual_answer=rag_result.get("answer", "Error"),
                            latency_ms=rag_result.get("latency_ms", 0),
                            passed=False,
                            failure_reasons=[f"RAG error: {rag_result['error']}"],
                        )
                        db.add(case_result)
                        error_count += 1
                        continue

                    # Evaluate quality
                    eval_result = await evaluator.evaluate_case(
                        query=tc.query,
                        actual_answer=rag_result["answer"],
                        expected_answer=tc.expected_answer,
                        retrieved_contexts=rag_result["retrieved_contexts"],
                        should_refuse=tc.should_refuse,
                        expected_tool_calls=tc.expected_tool_calls,
                        actual_tool_calls=rag_result.get("tool_calls"),
                    )

                    # Compute diffs
                    diff_result = diff_engine.compute_diff(
                        tc.expected_answer, rag_result["answer"]
                    )

                    # Create case result
                    case_result = CaseResult(
                        evaluation_id=evaluation.id,
                        test_case_id=tc.id,
                        actual_answer=rag_result["answer"],
                        retrieved_contexts=rag_result["retrieved_contexts"],
                        actual_tool_calls=rag_result.get("tool_calls"),
                        grounding_score=eval_result.get("grounding_score"),
                        correctness_score=eval_result.get("correctness_score"),
                        relevancy_score=eval_result.get("relevancy_score"),
                        hallucination_score=eval_result.get("hallucination_score"),
                        faithfulness_score=eval_result.get("faithfulness_score"),
                        refusal_detected=eval_result.get("refusal_detected"),
                        tool_accuracy_score=eval_result.get("tool_accuracy", {}).get("score") if isinstance(eval_result.get("tool_accuracy"), dict) else None,
                        answer_similarity_score=eval_result.get("answer_similarity_score"),
                        passed=eval_result.get("passed", False),
                        failure_reasons=eval_result.get("failure_reasons", []),
                        metric_details=eval_result.get("metric_details"),
                        diff_text=diff_result.get("diff_text"),
                        diff_data=diff_result.get("diff_data"),
                        latency_ms=rag_result.get("latency_ms", 0),
                    )
                    db.add(case_result)

                    if eval_result.get("passed", False):
                        passed_count += 1
                    else:
                        failed_count += 1

                    total_latency += rag_result.get("latency_ms", 0)

                    # Collect scores for aggregation
                    for metric in ["grounding", "correctness", "relevancy", "hallucination", "faithfulness"]:
                        score = eval_result.get(f"{metric}_score")
                        if score is not None:
                            all_scores[metric].append(score)

                except Exception as e:
                    logger.error("Case evaluation failed", test_case_id=str(tc.id), error=str(e))
                    case_result = CaseResult(
                        evaluation_id=evaluation.id,
                        test_case_id=tc.id,
                        passed=False,
                        failure_reasons=[f"Evaluation error: {str(e)}"],
                    )
                    db.add(case_result)
                    error_count += 1

            # Aggregate scores
            def avg(scores):
                return sum(scores) / len(scores) if scores else None

            evaluation.passed_cases = passed_count
            evaluation.failed_cases = failed_count
            evaluation.error_cases = error_count
            evaluation.grounding_score = avg(all_scores["grounding"])
            evaluation.correctness_score = avg(all_scores["correctness"])
            evaluation.relevancy_score = avg(all_scores["relevancy"])
            evaluation.hallucination_score = avg(all_scores["hallucination"])
            evaluation.faithfulness_score = avg(all_scores["faithfulness"])

            # Overall score = weighted average of non-None scores
            non_null = [
                s for s in [
                    evaluation.grounding_score,
                    evaluation.correctness_score,
                    evaluation.relevancy_score,
                    evaluation.faithfulness_score,
                ] if s is not None
            ]
            evaluation.overall_score = avg(non_null) if non_null else None

            evaluation.completed_at = datetime.now(timezone.utc)
            evaluation.duration_seconds = (
                evaluation.completed_at - evaluation.started_at
            ).total_seconds()
            evaluation.status = EvaluationStatus.COMPLETED

            # Run quality gate
            gate_service = QualityGateService(db)
            await gate_service.check_quality_gate(evaluation)

            # Create trend snapshot
            avg_latency = total_latency / len(test_cases) if test_cases else None
            pass_rate = passed_count / len(test_cases) if test_cases else None

            snapshot = TrendSnapshot(
                evaluation_id=evaluation.id,
                test_set_id=evaluation.test_set_id,
                model_version=evaluation.model_version,
                overall_score=evaluation.overall_score,
                grounding_score=evaluation.grounding_score,
                correctness_score=evaluation.correctness_score,
                relevancy_score=evaluation.relevancy_score,
                hallucination_score=evaluation.hallucination_score,
                faithfulness_score=evaluation.faithfulness_score,
                pass_rate=pass_rate,
                total_cases=len(test_cases),
                avg_latency_ms=avg_latency,
            )
            db.add(snapshot)

            await db.commit()

            # Notify completion
            await notification_manager.publish("notifications", {
                "type": "evaluation_completed",
                "evaluation_id": evaluation_id,
                "status": "completed",
                "overall_score": evaluation.overall_score,
                "pass_rate": pass_rate,
                "quality_gate": evaluation.quality_gate_result,
                "release_blocked": evaluation.release_blocked,
            })

            logger.info(
                "Evaluation completed",
                evaluation_id=evaluation_id,
                passed=passed_count,
                failed=failed_count,
                errors=error_count,
                overall_score=evaluation.overall_score,
            )

        except Exception as e:
            logger.error("Evaluation pipeline failed", evaluation_id=evaluation_id, error=str(e))

            # Mark as failed
            await db.rollback()
            result = await db.execute(
                select(Evaluation).where(Evaluation.id == UUID(evaluation_id))
            )
            evaluation = result.scalar_one_or_none()
            if evaluation:
                evaluation.status = EvaluationStatus.FAILED
                evaluation.completed_at = datetime.now(timezone.utc)
                await db.commit()

            await notification_manager.publish("notifications", {
                "type": "evaluation_failed",
                "evaluation_id": evaluation_id,
                "error": str(e),
            })


@celery_app.task(name="app.celery_app.tasks.run_evaluation_task", bind=True, max_retries=2)
def run_evaluation_task(self, evaluation_id: str):
    """Celery task wrapper for running evaluations asynchronously."""
    logger.info("Starting evaluation task", evaluation_id=evaluation_id)
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_run_evaluation(evaluation_id))
    except Exception as e:
        logger.error("Evaluation task error", evaluation_id=evaluation_id, error=str(e))
        raise self.retry(exc=e, countdown=30)
    finally:
        loop.close()
