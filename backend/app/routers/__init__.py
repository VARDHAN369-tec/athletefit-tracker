from .auth import router as auth_router
from .athlete import router as athlete_router
from .checkins import router as checkins_router
from .foods import router as foods_router
from .meals import router as meals_router
from .hydration import router as hydration_router
from .running import router as running_router
from .workouts import router as workouts_router
from .performance import router as performance_router
from .plan import router as plan_router
from .plans import router as plans_router
from .dashboard import router as dashboard_router
from .analytics import router as analytics_router

from .health import router as health_router

all_routers = [
    auth_router,
    athlete_router,
    health_router,
    checkins_router,
    foods_router,
    meals_router,
    hydration_router,
    running_router,
    workouts_router,
    performance_router,
    plan_router,
    plans_router,
    dashboard_router,
    analytics_router,
]
