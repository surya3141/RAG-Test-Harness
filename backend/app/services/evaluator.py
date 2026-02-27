"""
RAG Test Harness — Evaluation Service
Integrates DeepEval and Ragas for automated quality evaluation of RAG outputs.
"""

import logging
from typing import Any, Optional

import structlog
from deepeval.metrics import (
    AnswerRelevancyMetric,
    FaithfulnessMetric,
    HallucinationMetric,
    GEval,
)
from deepeval.test_case import LLMTestCase
from ragas import evaluate as ragas_evaluate
from ragas.metrics import (
    answer_correctness,
    answer_relevancy,
    answer_similarity_semantic,
    context_precision,
    context_recall,
    faithfulness,
)
from datasets import Dataset

from app.config import get_settings

logger = structlog.get_logger()
settings = get_settings()


class EvaluatorService:
    """
    Runs automated quality evaluations using DeepEval and Ragas.
    Supports grounding, correctness, refusal, tool accuracy,
    hallucination risk, faithfulness, and context metrics.
    """

    def __init__(self, evaluator: str = "deepeval"):
        """
        Args:
            evaluator: 'deepeval' or 'ragas' — which framework to use.
        """
        self.evaluator = evaluator

    # ─────────────────────────────────────────────────────────
    # DeepEval-based Evaluation
    # ─────────────────────────────────────────────────────────
    async def evaluate_with_deepeval(
        self,
        query: str,
        actual_answer: str,
        expected_answer: Optional[str],
        retrieved_contexts: list[str],
    ) -> dict[str, Any]:
        """Evaluate a single case using DeepEval metrics."""
        results = {}

        test_case = LLMTestCase(
            input=query,
            actual_output=actual_answer,
            expected_output=expected_answer,
            retrieval_context=retrieved_contexts,
        )

        # Faithfulness
        try:
            faithfulness_metric = FaithfulnessMetric(threshold=0.7)
            faithfulness_metric.measure(test_case)
            results["faithfulness"] = {
                "score": faithfulness_metric.score,
                "reason": faithfulness_metric.reason,
                "passed": faithfulness_metric.is_successful(),
            }
        except Exception as e:
            logger.warning("DeepEval faithfulness failed", error=str(e))
            results["faithfulness"] = {"score": None, "error": str(e)}

        # Relevancy
        try:
            relevancy_metric = AnswerRelevancyMetric(threshold=0.7)
            relevancy_metric.measure(test_case)
            results["relevancy"] = {
                "score": relevancy_metric.score,
                "reason": relevancy_metric.reason,
                "passed": relevancy_metric.is_successful(),
            }
        except Exception as e:
            logger.warning("DeepEval relevancy failed", error=str(e))
            results["relevancy"] = {"score": None, "error": str(e)}

        # Hallucination
        try:
            hallucination_metric = HallucinationMetric(threshold=0.5)
            hallucination_metric.measure(test_case)
            results["hallucination"] = {
                "score": hallucination_metric.score,
                "reason": hallucination_metric.reason,
                "passed": hallucination_metric.is_successful(),
            }
        except Exception as e:
            logger.warning("DeepEval hallucination failed", error=str(e))
            results["hallucination"] = {"score": None, "error": str(e)}

        # Correctness (using G-Eval)
        if expected_answer:
            try:
                correctness_metric = GEval(
                    name="Correctness",
                    criteria="Determine if the actual output matches the expected output factually.",
                    evaluation_params=[
                        LLMTestCase.__fields__["input"],
                        LLMTestCase.__fields__["actual_output"],
                        LLMTestCase.__fields__["expected_output"],
                    ],
                    threshold=0.7,
                )
                correctness_metric.measure(test_case)
                results["correctness"] = {
                    "score": correctness_metric.score,
                    "reason": correctness_metric.reason,
                    "passed": correctness_metric.is_successful(),
                }
            except Exception as e:
                logger.warning("DeepEval correctness failed", error=str(e))
                results["correctness"] = {"score": None, "error": str(e)}

        return results

    # ─────────────────────────────────────────────────────────
    # Ragas-based Evaluation
    # ─────────────────────────────────────────────────────────
    async def evaluate_with_ragas(
        self,
        query: str,
        actual_answer: str,
        expected_answer: Optional[str],
        retrieved_contexts: list[str],
    ) -> dict[str, Any]:
        """Evaluate a single case using Ragas metrics."""
        data = {
            "question": [query],
            "answer": [actual_answer],
            "contexts": [retrieved_contexts],
        }

        if expected_answer:
            data["ground_truth"] = [expected_answer]

        dataset = Dataset.from_dict(data)

        metrics = [faithfulness, answer_relevancy, context_precision]
        if expected_answer:
            metrics.extend([answer_correctness, answer_similarity_semantic, context_recall])

        try:
            ragas_result = ragas_evaluate(dataset=dataset, metrics=metrics)
            scores = ragas_result.to_pandas().iloc[0].to_dict()

            return {
                "faithfulness": {
                    "score": scores.get("faithfulness"),
                    "passed": (scores.get("faithfulness") or 0) >= settings.eval_grounding_threshold,
                },
                "relevancy": {
                    "score": scores.get("answer_relevancy"),
                    "passed": (scores.get("answer_relevancy") or 0) >= settings.eval_relevancy_threshold,
                },
                "context_precision": {
                    "score": scores.get("context_precision"),
                    "passed": True,
                },
                "correctness": {
                    "score": scores.get("answer_correctness"),
                    "passed": (scores.get("answer_correctness") or 0) >= settings.eval_correctness_threshold,
                } if expected_answer else {},
                "answer_similarity": {
                    "score": scores.get("answer_similarity"),
                    "passed": True,
                } if expected_answer else {},
                "context_recall": {
                    "score": scores.get("context_recall"),
                    "passed": True,
                } if expected_answer else {},
            }
        except Exception as e:
            logger.error("Ragas evaluation failed", error=str(e))
            return {"error": str(e)}

    # ─────────────────────────────────────────────────────────
    # Unified evaluate method
    # ─────────────────────────────────────────────────────────
    async def evaluate_case(
        self,
        query: str,
        actual_answer: str,
        expected_answer: Optional[str],
        retrieved_contexts: list[str],
        should_refuse: bool = False,
        expected_tool_calls: Optional[list[dict]] = None,
        actual_tool_calls: Optional[list[dict]] = None,
    ) -> dict[str, Any]:
        """
        Evaluate a single RAG test case across all applicable metrics.

        Returns a comprehensive results dict with scores for each metric,
        pass/fail status, and failure reasons.
        """
        results: dict[str, Any] = {}
        failure_reasons: list[str] = []

        # ── Refusal check ──────────────────────────────
        refusal_detected = self._detect_refusal(actual_answer)
        results["refusal_detected"] = refusal_detected

        if should_refuse:
            if not refusal_detected:
                failure_reasons.append("Expected refusal but model answered")
                results["refusal_passed"] = False
            else:
                results["refusal_passed"] = True
        elif refusal_detected:
            failure_reasons.append("Model refused to answer unexpectedly")
            results["refusal_passed"] = False

        # ── Tool accuracy ──────────────────────────────
        if expected_tool_calls is not None:
            tool_score = self._compute_tool_accuracy(expected_tool_calls, actual_tool_calls or [])
            results["tool_accuracy"] = {
                "score": tool_score,
                "passed": tool_score >= settings.eval_tool_accuracy_threshold,
            }
            if tool_score < settings.eval_tool_accuracy_threshold:
                failure_reasons.append(f"Tool accuracy {tool_score:.2f} below threshold {settings.eval_tool_accuracy_threshold}")

        # ── LLM-based metrics (DeepEval or Ragas) ──────
        if self.evaluator == "ragas":
            metric_results = await self.evaluate_with_ragas(
                query, actual_answer, expected_answer, retrieved_contexts,
            )
        else:
            metric_results = await self.evaluate_with_deepeval(
                query, actual_answer, expected_answer, retrieved_contexts,
            )

        results["metric_details"] = metric_results

        # Extract individual scores
        results["faithfulness_score"] = self._extract_score(metric_results, "faithfulness")
        results["relevancy_score"] = self._extract_score(metric_results, "relevancy")
        results["hallucination_score"] = self._extract_score(metric_results, "hallucination")
        results["correctness_score"] = self._extract_score(metric_results, "correctness")
        results["answer_similarity_score"] = self._extract_score(metric_results, "answer_similarity")

        # Grounding = average of faithfulness and context precision
        faith = results["faithfulness_score"]
        ctx_prec = self._extract_score(metric_results, "context_precision")
        if faith is not None and ctx_prec is not None:
            results["grounding_score"] = (faith + ctx_prec) / 2
        elif faith is not None:
            results["grounding_score"] = faith
        else:
            results["grounding_score"] = None

        # ── Threshold checks ───────────────────────────
        threshold_checks = [
            ("grounding_score", settings.eval_grounding_threshold, "Grounding"),
            ("correctness_score", settings.eval_correctness_threshold, "Correctness"),
            ("relevancy_score", settings.eval_relevancy_threshold, "Relevancy"),
        ]
        for key, threshold, label in threshold_checks:
            score = results.get(key)
            if score is not None and score < threshold:
                failure_reasons.append(f"{label} score {score:.2f} below threshold {threshold}")

        # Hallucination: lower is better
        hall_score = results.get("hallucination_score")
        if hall_score is not None and hall_score > settings.eval_hallucination_threshold:
            failure_reasons.append(
                f"Hallucination score {hall_score:.2f} above threshold {settings.eval_hallucination_threshold}"
            )

        results["failure_reasons"] = failure_reasons
        results["passed"] = len(failure_reasons) == 0

        return results

    # ─────────────────────────────────────────────────────────
    # Helper methods
    # ─────────────────────────────────────────────────────────
    @staticmethod
    def _detect_refusal(answer: str) -> bool:
        """Detect if the model refused to answer."""
        refusal_phrases = [
            "i don't have enough information",
            "i cannot answer",
            "i'm unable to",
            "i am unable to",
            "i don't know",
            "i can't answer",
            "not enough context",
            "outside my knowledge",
            "i'm sorry, i can't",
            "i apologize, but i cannot",
        ]
        answer_lower = answer.lower().strip()
        return any(phrase in answer_lower for phrase in refusal_phrases)

    @staticmethod
    def _compute_tool_accuracy(
        expected: list[dict], actual: list[dict]
    ) -> float:
        """Compute tool call accuracy as Jaccard similarity of tool names."""
        if not expected:
            return 1.0 if not actual else 0.0

        expected_names = {t.get("name", "") for t in expected}
        actual_names = {t.get("name", "") for t in actual}

        if not expected_names:
            return 1.0

        intersection = expected_names & actual_names
        union = expected_names | actual_names

        return len(intersection) / len(union) if union else 1.0

    @staticmethod
    def _extract_score(results: dict, metric_name: str) -> Optional[float]:
        metric = results.get(metric_name, {})
        if isinstance(metric, dict):
            return metric.get("score")
        return None


def get_evaluator(evaluator: str = "deepeval") -> EvaluatorService:
    """Factory to create an evaluator service."""
    return EvaluatorService(evaluator=evaluator)
