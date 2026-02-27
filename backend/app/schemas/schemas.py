"""
RAG Test Harness — Pydantic Schemas
Request/response models for all API endpoints.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ═══════════════════════════════════════════════════════════════
# Auth / User
# ═══════════════════════════════════════════════════════════════

class UserCreate(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=8)
    full_name: str = Field(..., max_length=255)
    role: str = "engineer"


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: str
    password: str


# ═══════════════════════════════════════════════════════════════
# Test Set
# ═══════════════════════════════════════════════════════════════

class TestSetCreate(BaseModel):
    name: str = Field(..., max_length=255, description="Name of the test set")
    description: Optional[str] = None
    version: str = Field(default="1.0.0", max_length=50)
    tags: Optional[list[str]] = None
    rag_config: Optional[dict[str, Any]] = None


class TestSetUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    version: Optional[str] = None
    tags: Optional[list[str]] = None
    rag_config: Optional[dict[str, Any]] = None
    is_active: Optional[bool] = None


class TestSetResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    version: str
    tags: Optional[list[str]]
    rag_config: Optional[dict[str, Any]]
    is_active: bool
    created_by: Optional[UUID]
    created_at: datetime
    updated_at: datetime
    test_case_count: int = 0

    model_config = {"from_attributes": True}


class TestSetListResponse(BaseModel):
    items: list[TestSetResponse]
    total: int
    page: int
    size: int


# ═══════════════════════════════════════════════════════════════
# Test Case
# ═══════════════════════════════════════════════════════════════

class TestCaseCreate(BaseModel):
    name: str = Field(..., max_length=255)
    query: str = Field(..., description="The user query to send to the RAG pipeline")
    expected_answer: Optional[str] = None
    expected_contexts: Optional[list[str]] = None
    expected_tool_calls: Optional[list[dict[str, Any]]] = None
    failure_rules: Optional[dict[str, Any]] = None
    metadata_: Optional[dict[str, Any]] = Field(None, alias="metadata")
    should_refuse: bool = False


class TestCaseUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    query: Optional[str] = None
    expected_answer: Optional[str] = None
    expected_contexts: Optional[list[str]] = None
    expected_tool_calls: Optional[list[dict[str, Any]]] = None
    failure_rules: Optional[dict[str, Any]] = None
    metadata_: Optional[dict[str, Any]] = Field(None, alias="metadata")
    should_refuse: Optional[bool] = None
    is_active: Optional[bool] = None


class TestCaseResponse(BaseModel):
    id: UUID
    test_set_id: UUID
    name: str
    query: str
    expected_answer: Optional[str]
    expected_contexts: Optional[list[str]]
    expected_tool_calls: Optional[list[dict[str, Any]]]
    failure_rules: Optional[dict[str, Any]]
    should_refuse: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TestCaseListResponse(BaseModel):
    items: list[TestCaseResponse]
    total: int
    page: int
    size: int


class TestCaseBulkCreate(BaseModel):
    """Bulk-create multiple test cases at once."""
    test_cases: list[TestCaseCreate]


# ═══════════════════════════════════════════════════════════════
# Evaluation
# ═══════════════════════════════════════════════════════════════

class EvaluationCreate(BaseModel):
    test_set_id: UUID
    name: Optional[str] = None
    rag_config: Optional[dict[str, Any]] = None
    model_version: Optional[str] = None
    ci_pipeline_id: Optional[str] = None
    ci_commit_sha: Optional[str] = None
    ci_branch: Optional[str] = None


class EvaluationResponse(BaseModel):
    id: UUID
    test_set_id: UUID
    name: Optional[str]
    status: str
    rag_config: Optional[dict[str, Any]]
    model_version: Optional[str]

    overall_score: Optional[float]
    grounding_score: Optional[float]
    correctness_score: Optional[float]
    relevancy_score: Optional[float]
    hallucination_score: Optional[float]
    faithfulness_score: Optional[float]

    total_cases: int
    passed_cases: int
    failed_cases: int
    error_cases: int

    quality_gate_result: Optional[str]
    quality_gate_details: Optional[dict[str, Any]]

    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[float]

    ci_pipeline_id: Optional[str]
    ci_commit_sha: Optional[str]
    ci_branch: Optional[str]
    release_blocked: bool

    triggered_by: Optional[UUID]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EvaluationListResponse(BaseModel):
    items: list[EvaluationResponse]
    total: int
    page: int
    size: int


class EvaluationSummary(BaseModel):
    """Compact evaluation summary for dashboard."""
    id: UUID
    test_set_name: str
    status: str
    overall_score: Optional[float]
    pass_rate: Optional[float]
    quality_gate_result: Optional[str]
    duration_seconds: Optional[float]
    created_at: datetime


# ═══════════════════════════════════════════════════════════════
# Case Result
# ═══════════════════════════════════════════════════════════════

class CaseResultResponse(BaseModel):
    id: UUID
    evaluation_id: UUID
    test_case_id: UUID

    actual_answer: Optional[str]
    retrieved_contexts: Optional[list[str]]
    actual_tool_calls: Optional[list[dict[str, Any]]]

    grounding_score: Optional[float]
    correctness_score: Optional[float]
    relevancy_score: Optional[float]
    hallucination_score: Optional[float]
    faithfulness_score: Optional[float]
    refusal_detected: Optional[bool]
    tool_accuracy_score: Optional[float]
    answer_similarity_score: Optional[float]

    passed: Optional[bool]
    failure_reasons: Optional[list[str]]
    metric_details: Optional[dict[str, Any]]

    diff_text: Optional[str]
    diff_data: Optional[dict[str, Any]]

    latency_ms: Optional[float]
    created_at: datetime

    model_config = {"from_attributes": True}


class CaseResultListResponse(BaseModel):
    items: list[CaseResultResponse]
    total: int


# ═══════════════════════════════════════════════════════════════
# Quality Gate / Thresholds
# ═══════════════════════════════════════════════════════════════

class QualityThresholdCreate(BaseModel):
    name: str = Field(..., max_length=255)
    metric_type: str
    min_threshold: float = Field(..., ge=0.0, le=1.0)
    max_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    is_blocking: bool = True


class QualityThresholdUpdate(BaseModel):
    name: Optional[str] = None
    min_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    max_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    is_blocking: Optional[bool] = None
    is_active: Optional[bool] = None


class QualityThresholdResponse(BaseModel):
    id: UUID
    name: str
    metric_type: str
    min_threshold: float
    max_threshold: Optional[float]
    is_blocking: bool
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class QualityGateCheckResponse(BaseModel):
    """Result of a quality gate check against an evaluation."""
    evaluation_id: UUID
    result: str  # passed / failed / warning
    release_blocked: bool
    details: list[dict[str, Any]]


# ═══════════════════════════════════════════════════════════════
# Alerts
# ═══════════════════════════════════════════════════════════════

class AlertResponse(BaseModel):
    id: UUID
    evaluation_id: Optional[UUID]
    severity: str
    title: str
    message: str
    metric_type: Optional[str]
    metric_value: Optional[float]
    threshold_value: Optional[float]
    is_acknowledged: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertListResponse(BaseModel):
    items: list[AlertResponse]
    total: int


# ═══════════════════════════════════════════════════════════════
# Trends / Dashboard
# ═══════════════════════════════════════════════════════════════

class TrendDataPoint(BaseModel):
    snapshot_at: datetime
    overall_score: Optional[float]
    grounding_score: Optional[float]
    correctness_score: Optional[float]
    relevancy_score: Optional[float]
    hallucination_score: Optional[float]
    faithfulness_score: Optional[float]
    pass_rate: Optional[float]
    total_cases: int
    avg_latency_ms: Optional[float]
    model_version: Optional[str]


class TrendResponse(BaseModel):
    test_set_id: UUID
    test_set_name: str
    data_points: list[TrendDataPoint]


class DashboardStats(BaseModel):
    total_test_sets: int
    total_test_cases: int
    total_evaluations: int
    recent_pass_rate: Optional[float]
    recent_overall_score: Optional[float]
    active_alerts: int
    releases_blocked: int
    avg_evaluation_time: Optional[float]


class DiffViewResponse(BaseModel):
    """Diff view between expected and actual output for a case result."""
    test_case_id: UUID
    test_case_name: str
    query: str
    expected_answer: Optional[str]
    actual_answer: Optional[str]
    diff_text: Optional[str]
    diff_data: Optional[dict[str, Any]]
    passed: Optional[bool]
    failure_reasons: Optional[list[str]]
