# RAG Test Harness

A comprehensive testing framework designed to automate the evaluation of Retrieval-Augmented Generation (RAG) AI flows. Built with FastAPI, LangChain, DeepEval/Ragas, and a Next.js dashboard.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Next.js Dashboard                       │
│  (Test Sets · Evaluations · Results · Quality Gates · Trends)│
├─────────────────────────────────────────────────────────────┤
│                     FastAPI Backend                          │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌───────────┐ │
│  │ Test Set  │  │ RAG Chain│  │ Evaluator │  │ Quality   │ │
│  │ Manager   │  │ (LangCh) │  │ (DeepEval)│  │ Gate      │ │
│  └──────────┘  └──────────┘  └───────────┘  └───────────┘ │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌───────────┐ │
│  │ Diff Eng │  │ Notifier │  │ Celery    │  │ Tracing   │ │
│  │ (stdlib) │  │ (WS/Redis│  │ Pipeline  │  │ (OTel)    │ │
│  └──────────┘  └──────────┘  └───────────┘  └───────────┘ │
├─────────────────────────────────────────────────────────────┤
│  PostgreSQL  │  Redis  │  ChromaDB  │  Jaeger              │
└─────────────────────────────────────────────────────────────┘
```

## Features

- **Test Set Management** – Create, organize, and version test cases with expected answers and ground-truth contexts
- **Automated RAG Evaluation** – Run test sets against your RAG pipeline via LangChain integration
- **Dual Evaluation Frameworks** – DeepEval and Ragas for faithfulness, relevancy, hallucination, correctness, and grounding metrics
- **Quality Gates** – Configurable thresholds that block releases when quality drops below acceptable levels
- **Diff Engine** – Side-by-side comparison of expected vs actual answers with unified diff and context overlap analysis
- **Real-time Notifications** – WebSocket-based live updates during evaluation runs via Redis pub/sub
- **Trend Analysis** – Historical quality metric visualization with 7/30/90-day windows
- **Alert System** – Automatic alerts for quality gate failures with severity levels
- **CI/CD Integration** – GitHub Actions workflow for automated pre-release quality checks
- **Distributed Tracing** – OpenTelemetry instrumentation with Jaeger backend

## Tech Stack

| Layer        | Technology                                  |
|-------------|---------------------------------------------|
| Backend     | FastAPI 0.115, Python 3.12, SQLAlchemy 2.0  |
| Database    | PostgreSQL 15, Alembic migrations            |
| Queue       | Celery + Redis                               |
| RAG         | LangChain 0.3, OpenAI, ChromaDB             |
| Evaluation  | DeepEval 1.4, Ragas 0.2                      |
| Frontend    | Next.js 14, React 18, TypeScript, Tailwind   |
| Charts      | Recharts (line, radar)                       |
| Tracing     | OpenTelemetry → Jaeger                       |
| Auth        | JWT (python-jose + passlib)                  |
| Container   | Docker multi-stage builds                    |

## Quick Start

### Prerequisites

- Docker & Docker Compose
- OpenAI API key (for RAG pipeline)

### 1. Clone & Configure

```bash
cd rag-test-harness
cp .env.example .env
# Edit .env and set your OPENAI_API_KEY
```

### 2. Start with Docker Compose

**Production mode:**
```bash
docker compose up -d
```

**Development mode (hot-reload):**
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

### 3. Access Services

| Service          | URL                          |
|-----------------|------------------------------|
| Frontend        | http://localhost:3001         |
| Backend API     | http://localhost:8001         |
| API Docs        | http://localhost:8001/docs    |
| Jaeger UI       | http://localhost:16687        |
| Flower (Celery) | http://localhost:5556         |

### 4. Create Your First Test Set

```bash
# Register a user
curl -X POST http://localhost:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "changeme123", "full_name": "Admin"}'

# Login
TOKEN=$(curl -s -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "changeme123"}' | jq -r .access_token)

# Create a test set
curl -X POST http://localhost:8001/api/v1/test-sets \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Product FAQ v1",
    "description": "Test cases for product knowledge base",
    "tags": ["production", "v1"]
  }'

# Add test cases
curl -X POST http://localhost:8001/api/v1/test-cases/bulk \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "test_set_id": "<TEST_SET_ID>",
    "cases": [
      {
        "question": "What is the return policy?",
        "expected_answer": "You can return items within 30 days of purchase.",
        "ground_truth_contexts": ["Our return policy allows returns within 30 days."],
        "expected_tools": ["knowledge_base_search"]
      }
    ]
  }'

# Trigger an evaluation
curl -X POST http://localhost:8001/api/v1/evaluations \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"test_set_id": "<TEST_SET_ID>", "name": "Pre-release check"}'
```

## Evaluation Metrics

| Metric           | Description                                     | Default Threshold |
|-----------------|--------------------------------------------------|-------------------|
| Grounding       | Is the answer grounded in retrieved contexts?     | ≥ 70%            |
| Correctness     | Does the answer match the expected answer?        | ≥ 80%            |
| Hallucination   | Does the answer contain fabricated information?   | ≤ 30%            |
| Relevancy       | Is the answer relevant to the question?           | ≥ 70%            |
| Faithfulness    | Is the answer faithful to the source material?    | (via DeepEval)    |
| Tool Accuracy   | Did the RAG pipeline use the correct tools?       | ≥ 90%            |
| Pass Rate       | Percentage of test cases that pass all thresholds | ≥ 80%            |

## Quality Gates

Quality gates define minimum/maximum thresholds for each metric. When configured as "blocking," they prevent releases if the evaluation fails to meet the criteria. Alerts are automatically created for quality gate failures.

Configure via the UI at `/quality-gates` or via the API:

```bash
curl -X POST http://localhost:8001/api/v1/quality-gates/thresholds \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "metric_name": "correctness",
    "min_threshold": 0.85,
    "block_release": true
  }'
```

## Project Structure

```
rag-test-harness/
├── backend/
│   ├── app/
│   │   ├── api/           # FastAPI route handlers
│   │   ├── celery_app/    # Celery tasks & config
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   ├── services/      # Business logic layer
│   │   │   ├── auth.py          # JWT authentication
│   │   │   ├── rag_chain.py     # LangChain RAG pipeline
│   │   │   ├── evaluator.py     # DeepEval/Ragas evaluation
│   │   │   ├── quality_gate.py  # Release gating logic
│   │   │   ├── diff_engine.py   # Answer diff computation
│   │   │   └── notifications.py # WebSocket notifications
│   │   ├── tracing/       # OpenTelemetry setup
│   │   ├── config.py      # Pydantic Settings
│   │   ├── database.py    # SQLAlchemy async engine
│   │   └── main.py        # FastAPI application
│   ├── alembic/           # Database migrations
│   ├── tests/             # Pytest test suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js App Router pages
│   │   ├── components/    # React components
│   │   └── lib/           # API client & utilities
│   ├── Dockerfile
│   └── package.json
├── .github/workflows/     # CI/CD pipeline
├── docker-compose.yml     # Production config
├── docker-compose.dev.yml # Dev override (hot-reload)
├── .env.example
└── README.md
```

## Development

### Backend (local)

```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8001
```

### Frontend (local)

```bash
cd frontend
npm install
npm run dev
```

### Running Tests

```bash
cd backend
pytest tests/ -v
```

### Database Migrations

```bash
cd backend
# Create a new migration
alembic revision --autogenerate -m "description"
# Apply migrations
alembic upgrade head
# Rollback
alembic downgrade -1
```

## CI/CD

The GitHub Actions workflow (`.github/workflows/ci.yml`) runs on every push to `main`/`develop` and on pull requests:

1. **Backend Tests** – Linting (ruff), type checking (mypy), pytest with real PostgreSQL/Redis
2. **Frontend Checks** – TypeScript compilation, Next.js lint, production build
3. **Docker Build** – Validates both backend and frontend Docker images build successfully
4. **Quality Gate** – Final check that all stages passed before merge

## License

MIT
