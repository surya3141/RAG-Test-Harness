from app.api.auth import router as auth_router
from app.api.test_sets import router as test_sets_router
from app.api.test_cases import router as test_cases_router
from app.api.evaluations import router as evaluations_router
from app.api.results import router as results_router
from app.api.quality_gates import router as quality_gates_router
from app.api.dashboard import router as dashboard_router
from app.api.notifications import router as notifications_router

__all__ = [
    "auth_router",
    "test_sets_router",
    "test_cases_router",
    "evaluations_router",
    "results_router",
    "quality_gates_router",
    "dashboard_router",
    "notifications_router",
]
