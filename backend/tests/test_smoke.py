"""Smoke tests for RAG Test Harness API."""

import pytest


class TestHealthEndpoints:
    """Basic smoke tests to verify the app loads correctly."""

    def test_health_endpoint(self):
        """Placeholder — verifies test harness runs."""
        assert True

    def test_config_loads(self):
        """Verify configuration module loads with correct defaults."""
        from app.config import get_settings
        settings = get_settings()
        assert settings.app_name == "RAGTestHarness"
        assert settings.api_v1_prefix == "/api/v1"
        assert settings.eval_grounding_threshold == 0.7
        assert settings.quality_gate_enabled is True

    def test_models_importable(self):
        """Verify all database models can be imported."""
        from app.models.models import (
            User,
            TestSet,
            TestCase,
            Evaluation,
            CaseResult,
            QualityThreshold,
            Alert,
            TrendSnapshot,
            UserRole,
            EvaluationStatus,
            QualityGateResult,
            MetricType,
            AlertSeverity,
        )
        assert EvaluationStatus.COMPLETED.value == "completed"
        assert UserRole.ADMIN.value == "admin"
        assert QualityGateResult.PASSED.value == "passed"
        assert MetricType.GROUNDING.value == "grounding"
        assert AlertSeverity.CRITICAL.value == "critical"

    def test_schemas_importable(self):
        """Verify all Pydantic schemas can be imported."""
        from app.schemas.schemas import (
            TestSetCreate,
            TestSetResponse,
            TestCaseCreate,
            TestCaseResponse,
            EvaluationCreate,
            EvaluationResponse,
            CaseResultResponse,
            QualityThresholdCreate,
            QualityGateCheckResponse,
            DashboardStats,
            DiffViewResponse,
            TrendResponse,
            AlertResponse,
        )
        assert TestSetCreate is not None
        assert DashboardStats is not None

    def test_celery_app_importable(self):
        """Verify Celery app can be imported."""
        from app.celery_app import celery_app
        assert celery_app.main == "rag_test_harness"

    def test_diff_engine(self):
        """Verify diff engine computes correct diffs."""
        from app.services.diff_engine import DiffEngine

        engine = DiffEngine()
        result = engine.compute_diff(
            "The capital of France is Paris.",
            "The capital of France is Lyon."
        )
        assert result["diff_text"] is not None
        assert result["diff_data"]["total_changes"] > 0
        assert 0 <= result["diff_data"]["similarity_ratio"] <= 1

    def test_diff_engine_identical(self):
        """Verify diff engine handles identical texts."""
        from app.services.diff_engine import DiffEngine

        engine = DiffEngine()
        result = engine.compute_diff("Hello world", "Hello world")
        assert result["diff_text"] is None or result["diff_text"] == ""
        assert result["diff_data"]["total_changes"] == 0
        assert result["diff_data"]["similarity_ratio"] == 1.0

    def test_diff_engine_context_diff(self):
        """Verify context diff computation."""
        from app.services.diff_engine import DiffEngine

        engine = DiffEngine()
        result = engine.compute_context_diff(
            expected_contexts=["doc1", "doc2", "doc3"],
            actual_contexts=["doc2", "doc3", "doc4"],
        )
        assert result["overlap_count"] == 2
        assert result["missing_count"] == 1
        assert result["extra_count"] == 1
        assert 0 <= result["f1"] <= 1
