"""
RAG Test Harness — SQLAlchemy Models
Defines the complete PostgreSQL schema for test sets, test cases,
evaluations, results, quality gates, and alerting.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


# ═══════════════════════════════════════════════════════════════
# Enums
# ═══════════════════════════════════════════════════════════════

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    ENGINEER = "engineer"
    VIEWER = "viewer"


class EvaluationStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class QualityGateResult(str, enum.Enum):
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    SKIPPED = "skipped"


class MetricType(str, enum.Enum):
    GROUNDING = "grounding"
    CORRECTNESS = "correctness"
    RELEVANCY = "relevancy"
    HALLUCINATION = "hallucination"
    REFUSAL = "refusal"
    TOOL_ACCURACY = "tool_accuracy"
    FAITHFULNESS = "faithfulness"
    CONTEXT_PRECISION = "context_precision"
    CONTEXT_RECALL = "context_recall"
    ANSWER_SIMILARITY = "answer_similarity"


class AlertSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


# ═══════════════════════════════════════════════════════════════
# Models
# ═══════════════════════════════════════════════════════════════

class User(Base):
    """Application user with role-based access."""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.ENGINEER)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    test_sets = relationship("TestSet", back_populates="created_by_user")
    evaluations = relationship("Evaluation", back_populates="triggered_by_user")


class TestSet(Base):
    """
    A named collection of test cases.
    Groups related queries/expected-answer pairs for batch evaluation.
    """
    __tablename__ = "test_sets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    version = Column(String(50), nullable=False, default="1.0.0")
    tags = Column(JSONB, nullable=True, default=list)
    rag_config = Column(JSONB, nullable=True, comment="RAG model/version config override")
    is_active = Column(Boolean, default=True)

    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    created_by_user = relationship("User", back_populates="test_sets")
    test_cases = relationship("TestCase", back_populates="test_set", cascade="all, delete-orphan")
    evaluations = relationship("Evaluation", back_populates="test_set")

    __table_args__ = (
        Index("ix_test_sets_name_version", "name", "version"),
    )


class TestCase(Base):
    """
    An individual test case: a query, expected answer, context docs,
    expected tool calls, and failure rules.
    """
    __tablename__ = "test_cases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_set_id = Column(UUID(as_uuid=True), ForeignKey("test_sets.id", ondelete="CASCADE"), nullable=False)

    name = Column(String(255), nullable=False)
    query = Column(Text, nullable=False, comment="The user query to send to the RAG pipeline")
    expected_answer = Column(Text, nullable=True, comment="Gold-standard expected answer")
    expected_contexts = Column(JSONB, nullable=True, comment="List of expected context passages")
    expected_tool_calls = Column(JSONB, nullable=True, comment="Expected tool/function calls")
    failure_rules = Column(JSONB, nullable=True, comment="Custom failure conditions (JSON logic)")
    metadata_ = Column("metadata", JSONB, nullable=True, comment="Arbitrary metadata")
    should_refuse = Column(Boolean, default=False, comment="Whether the model should refuse to answer")

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    test_set = relationship("TestSet", back_populates="test_cases")
    case_results = relationship("CaseResult", back_populates="test_case", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_test_cases_test_set_id", "test_set_id"),
    )


class Evaluation(Base):
    """
    A single evaluation run — executes all test cases in a test set
    through the RAG pipeline and scores them.
    """
    __tablename__ = "evaluations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_set_id = Column(UUID(as_uuid=True), ForeignKey("test_sets.id"), nullable=False)

    name = Column(String(255), nullable=True)
    status = Column(Enum(EvaluationStatus), nullable=False, default=EvaluationStatus.PENDING)
    rag_config = Column(JSONB, nullable=True, comment="RAG config snapshot used for this evaluation")
    model_version = Column(String(100), nullable=True)

    # Aggregate scores
    overall_score = Column(Float, nullable=True)
    grounding_score = Column(Float, nullable=True)
    correctness_score = Column(Float, nullable=True)
    relevancy_score = Column(Float, nullable=True)
    hallucination_score = Column(Float, nullable=True)
    faithfulness_score = Column(Float, nullable=True)

    total_cases = Column(Integer, default=0)
    passed_cases = Column(Integer, default=0)
    failed_cases = Column(Integer, default=0)
    error_cases = Column(Integer, default=0)

    # Quality gate
    quality_gate_result = Column(Enum(QualityGateResult), nullable=True)
    quality_gate_details = Column(JSONB, nullable=True)

    # Timing
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Float, nullable=True)

    # CI/CD integration
    ci_pipeline_id = Column(String(255), nullable=True, comment="CI/CD pipeline ID")
    ci_commit_sha = Column(String(100), nullable=True)
    ci_branch = Column(String(255), nullable=True)
    release_blocked = Column(Boolean, default=False)

    triggered_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    test_set = relationship("TestSet", back_populates="evaluations")
    triggered_by_user = relationship("User", back_populates="evaluations")
    case_results = relationship("CaseResult", back_populates="evaluation", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="evaluation", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_evaluations_test_set_status", "test_set_id", "status"),
        Index("ix_evaluations_created_at", "created_at"),
    )


class CaseResult(Base):
    """
    Result of evaluating a single test case within an evaluation run.
    Stores the RAG output, retrieved contexts, individual metric scores, and diffs.
    """
    __tablename__ = "case_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_id = Column(UUID(as_uuid=True), ForeignKey("evaluations.id", ondelete="CASCADE"), nullable=False)
    test_case_id = Column(UUID(as_uuid=True), ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False)

    # RAG output
    actual_answer = Column(Text, nullable=True)
    retrieved_contexts = Column(JSONB, nullable=True, comment="Actual retrieved context documents")
    actual_tool_calls = Column(JSONB, nullable=True, comment="Actual tool/function calls made")

    # Individual metric scores
    grounding_score = Column(Float, nullable=True)
    correctness_score = Column(Float, nullable=True)
    relevancy_score = Column(Float, nullable=True)
    hallucination_score = Column(Float, nullable=True)
    faithfulness_score = Column(Float, nullable=True)
    refusal_detected = Column(Boolean, nullable=True)
    tool_accuracy_score = Column(Float, nullable=True)
    answer_similarity_score = Column(Float, nullable=True)

    # Overall
    passed = Column(Boolean, nullable=True)
    failure_reasons = Column(JSONB, nullable=True, comment="List of failure reason strings")
    metric_details = Column(JSONB, nullable=True, comment="Full metric breakdown from evaluator")

    # Diff information
    diff_text = Column(Text, nullable=True, comment="Unified diff between expected and actual")
    diff_data = Column(JSONB, nullable=True, comment="Structured diff with change annotations")

    # Timing
    latency_ms = Column(Float, nullable=True, comment="RAG response latency in milliseconds")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    evaluation = relationship("Evaluation", back_populates="case_results")
    test_case = relationship("TestCase", back_populates="case_results")

    __table_args__ = (
        Index("ix_case_results_evaluation_id", "evaluation_id"),
        Index("ix_case_results_test_case_id", "test_case_id"),
        Index("ix_case_results_passed", "passed"),
    )


class QualityThreshold(Base):
    """
    Configurable quality thresholds for the quality gate.
    When an evaluation's scores fall below these, releases can be blocked.
    """
    __tablename__ = "quality_thresholds"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True)
    metric_type = Column(Enum(MetricType), nullable=False)
    min_threshold = Column(Float, nullable=False, comment="Minimum acceptable score (0.0 - 1.0)")
    max_threshold = Column(Float, nullable=True, comment="Maximum acceptable score (for hallucination)")
    is_blocking = Column(Boolean, default=True, comment="Whether failing blocks release")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Alert(Base):
    """
    Alert generated when evaluation quality drops below thresholds
    or other notable events occur.
    """
    __tablename__ = "alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_id = Column(UUID(as_uuid=True), ForeignKey("evaluations.id", ondelete="CASCADE"), nullable=True)
    severity = Column(Enum(AlertSeverity), nullable=False, default=AlertSeverity.WARNING)
    title = Column(String(500), nullable=False)
    message = Column(Text, nullable=False)
    metric_type = Column(Enum(MetricType), nullable=True)
    metric_value = Column(Float, nullable=True)
    threshold_value = Column(Float, nullable=True)
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    evaluation = relationship("Evaluation", back_populates="alerts")


class TrendSnapshot(Base):
    """
    Periodic snapshot of evaluation metrics for historical trend analysis.
    """
    __tablename__ = "trend_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_id = Column(UUID(as_uuid=True), ForeignKey("evaluations.id"), nullable=False)
    test_set_id = Column(UUID(as_uuid=True), ForeignKey("test_sets.id"), nullable=False)
    model_version = Column(String(100), nullable=True)

    overall_score = Column(Float, nullable=True)
    grounding_score = Column(Float, nullable=True)
    correctness_score = Column(Float, nullable=True)
    relevancy_score = Column(Float, nullable=True)
    hallucination_score = Column(Float, nullable=True)
    faithfulness_score = Column(Float, nullable=True)
    pass_rate = Column(Float, nullable=True)

    total_cases = Column(Integer, default=0)
    avg_latency_ms = Column(Float, nullable=True)

    snapshot_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_trend_snapshots_test_set_id", "test_set_id"),
        Index("ix_trend_snapshots_snapshot_at", "snapshot_at"),
    )
