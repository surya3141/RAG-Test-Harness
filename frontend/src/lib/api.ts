const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

async function fetchAPI<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${endpoint}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || 'API request failed');
  }
  return res.json();
}

// ── Dashboard ────────────────────────────────────────────────
export const getDashboardStats = () => fetchAPI<DashboardStats>('/dashboard/stats');
export const getAlerts = (acknowledged?: boolean) =>
  fetchAPI<AlertListResponse>(`/dashboard/alerts${acknowledged !== undefined ? `?acknowledged=${acknowledged}` : ''}`);
export const acknowledgeAlert = (id: string) =>
  fetchAPI<void>(`/dashboard/alerts/${id}/acknowledge`, { method: 'POST' });
export const getTrends = (testSetId: string, days = 30) =>
  fetchAPI<TrendResponse>(`/dashboard/trends/${testSetId}?days=${days}`);

// ── Test Sets ────────────────────────────────────────────────
export const getTestSets = (page = 1, size = 20) =>
  fetchAPI<TestSetListResponse>(`/test-sets?page=${page}&size=${size}`);
export const getTestSet = (id: string) => fetchAPI<TestSetResponse>(`/test-sets/${id}`);
export const createTestSet = (data: TestSetCreate) =>
  fetchAPI<TestSetResponse>('/test-sets', { method: 'POST', body: JSON.stringify(data) });
export const updateTestSet = (id: string, data: Partial<TestSetCreate>) =>
  fetchAPI<TestSetResponse>(`/test-sets/${id}`, { method: 'PATCH', body: JSON.stringify(data) });
export const deleteTestSet = (id: string) =>
  fetchAPI<void>(`/test-sets/${id}`, { method: 'DELETE' });

// ── Test Cases ───────────────────────────────────────────────
export const getTestCases = (testSetId: string, page = 1, size = 50) =>
  fetchAPI<TestCaseListResponse>(`/test-sets/${testSetId}/test-cases?page=${page}&size=${size}`);
export const createTestCase = (testSetId: string, data: TestCaseCreate) =>
  fetchAPI<TestCaseResponse>(`/test-sets/${testSetId}/test-cases`, { method: 'POST', body: JSON.stringify(data) });
export const bulkCreateTestCases = (testSetId: string, data: { test_cases: TestCaseCreate[] }) =>
  fetchAPI<TestCaseResponse[]>(`/test-sets/${testSetId}/test-cases/bulk`, { method: 'POST', body: JSON.stringify(data) });

// ── Evaluations ──────────────────────────────────────────────
export const getEvaluations = (page = 1, size = 20, testSetId?: string) =>
  fetchAPI<EvaluationListResponse>(`/evaluations?page=${page}&size=${size}${testSetId ? `&test_set_id=${testSetId}` : ''}`);
export const getEvaluation = (id: string) => fetchAPI<EvaluationResponse>(`/evaluations/${id}`);
export const triggerEvaluation = (data: EvaluationCreate) =>
  fetchAPI<EvaluationResponse>('/evaluations', { method: 'POST', body: JSON.stringify(data) });
export const getRecentEvaluations = (limit = 10) =>
  fetchAPI<EvaluationSummary[]>(`/evaluations/recent?limit=${limit}`);
export const cancelEvaluation = (id: string) =>
  fetchAPI<EvaluationResponse>(`/evaluations/${id}/cancel`, { method: 'POST' });

// ── Results ──────────────────────────────────────────────────
export const getCaseResults = (evaluationId: string, passed?: boolean, page = 1, size = 50) =>
  fetchAPI<CaseResultListResponse>(`/results/evaluations/${evaluationId}?page=${page}&size=${size}${passed !== undefined ? `&passed=${passed}` : ''}`);
export const getCaseResult = (id: string) => fetchAPI<CaseResultResponse>(`/results/case/${id}`);
export const getDiffView = (caseResultId: string) =>
  fetchAPI<DiffViewResponse>(`/results/diff/${caseResultId}`);
export const getFailures = (evaluationId: string) =>
  fetchAPI<CaseResultListResponse>(`/results/evaluations/${evaluationId}/failures`);
export const getDiffs = (evaluationId: string, onlyFailures = false) =>
  fetchAPI<DiffViewResponse[]>(`/results/evaluations/${evaluationId}/diffs?only_failures=${onlyFailures}`);

// ── Quality Gates ────────────────────────────────────────────
export const getThresholds = () => fetchAPI<QualityThresholdResponse[]>('/quality-gates/thresholds');
export const createThreshold = (data: QualityThresholdCreate) =>
  fetchAPI<QualityThresholdResponse>('/quality-gates/thresholds', { method: 'POST', body: JSON.stringify(data) });
export const checkQualityGate = (evaluationId: string) =>
  fetchAPI<QualityGateCheckResponse>(`/quality-gates/check/${evaluationId}`, { method: 'POST' });

// ── Quality Gate Management ──────────────────────────────────
export const updateThreshold = (id: string, data: Partial<QualityThresholdCreate> & { block_release?: boolean }) =>
  fetchAPI<QualityThresholdResponse>(`/quality-gates/thresholds/${id}`, { method: 'PATCH', body: JSON.stringify(data) });
export const deleteThreshold = (id: string) =>
  fetchAPI<void>(`/quality-gates/thresholds/${id}`, { method: 'DELETE' });

// ── Convenience Aliases (used by pages) ──────────────────────
// Dashboard
export const fetchDashboardStats = getDashboardStats;
export const fetchDashboardAlerts = (limit = 50) => getAlerts().then((r) => r.items.slice(0, limit));
export const fetchDashboardTrends = async (days = 30): Promise<TrendDataPoint[]> => {
  const sets = await getTestSets(1, 1);
  if (sets.items.length === 0) return [];
  const res = await getTrends(sets.items[0].id, days);
  return res.data_points;
};

// Test Sets
export const fetchTestSets = (skip = 0, limit = 20) =>
  getTestSets(Math.floor(skip / limit) + 1, limit).then((r) => ({ items: r.items as TestSetOut[], total: r.total }));

// Evaluations
export const fetchEvaluations = (skip = 0, limit = 20) =>
  getEvaluations(Math.floor(skip / limit) + 1, limit).then((r) => ({
    items: r.items.map((e) => ({
      id: e.id,
      name: e.name,
      test_set_name: '',
      status: e.status,
      overall_score: e.overall_score,
      pass_rate: e.passed_cases > 0 ? e.passed_cases / (e.total_cases || 1) : null,
      quality_gate_result: e.quality_gate_result,
      duration_seconds: e.duration_seconds ?? null,
      created_at: e.created_at,
    } satisfies EvaluationSummary)),
    total: r.total,
  }));

// Results
export const fetchEvaluationResults = async (evalId: string): Promise<CaseResultOut[]> => {
  const res = await getCaseResults(evalId, undefined, 1, 200);
  return res.items.map((r) => ({
    ...r,
    question: null,
    expected_answer: null,
    diff_result: null,
  }));
};

// Quality Thresholds
export const fetchQualityThresholds = (): Promise<QualityThresholdOut[]> =>
  getThresholds().then((items) =>
    items.map((t) => ({
      id: t.id,
      metric_name: t.metric_type,
      min_threshold: t.min_threshold,
      max_threshold: t.max_threshold,
      block_release: t.is_blocking,
      created_at: t.created_at,
    }))
  );
export const createQualityThreshold = (data: { metric_name: string; min_threshold?: number; max_threshold?: number; block_release?: boolean }) =>
  createThreshold({ name: data.metric_name, metric_type: data.metric_name, min_threshold: data.min_threshold ?? 0.5, max_threshold: data.max_threshold, is_blocking: data.block_release });
export const updateQualityThreshold = (id: string, data: { block_release?: boolean }) =>
  updateThreshold(id, { block_release: data.block_release });
export const deleteQualityThreshold = (id: string) => deleteThreshold(id);

// ── Page-Facing Type Aliases ─────────────────────────────────
export type TestSetOut = TestSetResponse & { case_count?: number };
export type CaseResultOut = CaseResultResponse & { question: string | null; expected_answer: string | null; diff_result: DiffResult | null };
export type DiffResult = { diff_text: string | null; changes: Record<string, unknown>[] };
export type AlertOut = AlertResponse & { acknowledged_at: string | null };
export type QualityThresholdOut = { id: string; metric_name: string; min_threshold: number; max_threshold: number | null; block_release: boolean; created_at: string };

// ── Types ────────────────────────────────────────────────────
export interface DashboardStats {
  total_test_sets: number;
  total_test_cases: number;
  total_evaluations: number;
  recent_pass_rate: number | null;
  recent_overall_score: number | null;
  active_alerts: number;
  releases_blocked: number;
  avg_evaluation_time: number | null;
}

export interface TestSetCreate { name: string; description?: string; version?: string; tags?: string[]; rag_config?: Record<string, unknown>; }
export interface TestSetResponse { id: string; name: string; description: string | null; version: string; tags: string[] | null; rag_config: Record<string, unknown> | null; is_active: boolean; created_by: string | null; created_at: string; updated_at: string; test_case_count: number; }
export interface TestSetListResponse { items: TestSetResponse[]; total: number; page: number; size: number; }

export interface TestCaseCreate { name: string; query: string; expected_answer?: string; expected_contexts?: string[]; expected_tool_calls?: Record<string, unknown>[]; failure_rules?: Record<string, unknown>; metadata?: Record<string, unknown>; should_refuse?: boolean; }
export interface TestCaseResponse { id: string; test_set_id: string; name: string; query: string; expected_answer: string | null; expected_contexts: string[] | null; expected_tool_calls: Record<string, unknown>[] | null; failure_rules: Record<string, unknown> | null; should_refuse: boolean; is_active: boolean; created_at: string; updated_at: string; }
export interface TestCaseListResponse { items: TestCaseResponse[]; total: number; page: number; size: number; }

export interface EvaluationCreate { test_set_id: string; name?: string; rag_config?: Record<string, unknown>; model_version?: string; ci_pipeline_id?: string; ci_commit_sha?: string; ci_branch?: string; }
export interface EvaluationResponse { id: string; test_set_id: string; name: string | null; status: string; rag_config: Record<string, unknown> | null; model_version: string | null; overall_score: number | null; grounding_score: number | null; correctness_score: number | null; relevancy_score: number | null; hallucination_score: number | null; faithfulness_score: number | null; total_cases: number; passed_cases: number; failed_cases: number; error_cases: number; quality_gate_result: string | null; quality_gate_details: Record<string, unknown> | null; started_at: string | null; completed_at: string | null; duration_seconds: number | null; ci_pipeline_id: string | null; ci_commit_sha: string | null; ci_branch: string | null; release_blocked: boolean; triggered_by: string | null; created_at: string; updated_at: string; }
export interface EvaluationListResponse { items: EvaluationResponse[]; total: number; page: number; size: number; }
export interface EvaluationSummary { id: string; test_set_name: string; status: string; overall_score: number | null; pass_rate: number | null; quality_gate_result: string | null; duration_seconds: number | null; created_at: string; }

export interface CaseResultResponse { id: string; evaluation_id: string; test_case_id: string; actual_answer: string | null; retrieved_contexts: string[] | null; actual_tool_calls: Record<string, unknown>[] | null; grounding_score: number | null; correctness_score: number | null; relevancy_score: number | null; hallucination_score: number | null; faithfulness_score: number | null; refusal_detected: boolean | null; tool_accuracy_score: number | null; answer_similarity_score: number | null; passed: boolean | null; failure_reasons: string[] | null; metric_details: Record<string, unknown> | null; diff_text: string | null; diff_data: Record<string, unknown> | null; latency_ms: number | null; created_at: string; }
export interface CaseResultListResponse { items: CaseResultResponse[]; total: number; }

export interface DiffViewResponse { test_case_id: string; test_case_name: string; query: string; expected_answer: string | null; actual_answer: string | null; diff_text: string | null; diff_data: Record<string, unknown> | null; passed: boolean | null; failure_reasons: string[] | null; }

export interface QualityThresholdCreate { name: string; metric_type: string; min_threshold: number; max_threshold?: number; is_blocking?: boolean; }
export interface QualityThresholdResponse { id: string; name: string; metric_type: string; min_threshold: number; max_threshold: number | null; is_blocking: boolean; is_active: boolean; created_at: string; }
export interface QualityGateCheckResponse { evaluation_id: string; result: string; release_blocked: boolean; details: Record<string, unknown>[]; }

export interface AlertResponse { id: string; evaluation_id: string | null; severity: string; title: string; message: string; metric_type: string | null; metric_value: number | null; threshold_value: number | null; is_acknowledged: boolean; created_at: string; }
export interface AlertListResponse { items: AlertResponse[]; total: number; }

export interface TrendDataPoint { snapshot_at: string; overall_score: number | null; grounding_score: number | null; correctness_score: number | null; relevancy_score: number | null; hallucination_score: number | null; faithfulness_score: number | null; pass_rate: number | null; total_cases: number; avg_latency_ms: number | null; model_version: string | null; }
export interface TrendResponse { test_set_id: string; test_set_name: string; data_points: TrendDataPoint[]; }
