from routers.auth_router import router as auth_router
from routers.users_router import router as users_router
from routers.tasks_router import router as tasks_router

__all__ = ["auth_router", "users_router", "tasks_router"]
