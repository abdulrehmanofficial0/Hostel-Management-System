from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import BASE_DIR, settings
from app.core.database import ensure_runtime_schema
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging


configure_logging()


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.APP_NAME,
        description=(
            "HotelX Pro — Smart Hotel Management System API with separated role routers, "
            "granular RBAC, concurrency-safe reservations, folio billing, housekeeping, "
            "maintenance, restaurant, inventory, and reporting."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def no_cache_ui_assets(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/ui") or request.url.path == "/":
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
        return response

    register_exception_handlers(application)
    ensure_runtime_schema()
    application.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @application.get("/health", tags=["System"])
    def health_check() -> dict:
        return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}

    frontend_dir: Path = BASE_DIR / "frontend"
    if frontend_dir.exists():
        application.mount("/ui", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")

        @application.get("/", include_in_schema=False)
        def root_redirect() -> RedirectResponse:
            return RedirectResponse(url="/ui/pages/auth/login.html")

    return application


app = create_app()
