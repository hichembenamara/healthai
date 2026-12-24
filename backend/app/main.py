from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import setup_logging
from app.core.middleware import RequestLogMiddleware
from app.core.rate_limit import install_rate_limiter
from app.db.demo_accounts import ensure_demo_accounts
from app.db.session import get_session_factory
from app.modules.api import api_router

logger = logging.getLogger(__name__)

MEDIA_MOUNTS = {
    "/media/exercises": "exercisedb_v1_sample",
    "/media/organisations": "organisme",
    "/media/progression": "before after",
    "/media/avatars": "uploads/avatars",
}

try:
    from fastapi.middleware.cors import CORSMiddleware
except ImportError:  # pragma: no cover
    CORSMiddleware = None  # type: ignore[assignment]

from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(level=settings.log_level, json_logs=settings.log_json)

    fastapi_app = FastAPI(
        title=settings.app_name,
        description="API REST francaise pour HealthAI Coaching.",
        version="0.1.0",
        openapi_url=None,  # Disable automatic OpenAPI schema generation
        docs_url=None,      # Disable automatic Swagger docs generation
        redoc_url=None,     # Disable automatic ReDoc generation
    )

    # Ordre conseillé : logging tout devant pour tracer même les erreurs CORS.
    fastapi_app.add_middleware(RequestLogMiddleware)
    if CORSMiddleware is not None:
        fastapi_app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["*"],
            max_age=600,
        )

    # Durcissement réseau / HTTPS — no-op en dev (allowed_hosts=["*"], force_https=False).
    if settings.allowed_hosts != ["*"]:
        fastapi_app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)
    if settings.force_https:
        # HSTS posé en couche interne ; HTTPSRedirect ajouté après => couche externe (LIFO).
        @fastapi_app.middleware("http")
        async def _hsts_header(request: Request, call_next):
            response = await call_next(request)
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=63072000; includeSubDomains"
            )
            return response

        # NB : derrière un reverse-proxy TLS, lancer uvicorn avec --forwarded-allow-ips
        # pour que le schéma https soit correctement détecté.
        fastapi_app.add_middleware(HTTPSRedirectMiddleware)

    install_rate_limiter(fastapi_app)
    register_error_handlers(fastapi_app)

    media_root = Path(settings.media_root)
    if not media_root.is_absolute():
        for candidate in (Path.cwd() / media_root, Path.cwd().parent / media_root, Path("/app") / media_root):
            if candidate.exists():
                media_root = candidate
                break
    for mount_path, subdir in MEDIA_MOUNTS.items():
        target = media_root / subdir
        if mount_path == "/media/avatars":
            if settings.avatar_directory:
                target = Path(settings.avatar_directory)
            target.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.is_dir():
            fastapi_app.mount(mount_path, StaticFiles(directory=str(target)), name=mount_path.strip("/"))
        else:
            logger.warning("Media directory missing for %s: %s", mount_path, target)

    fastapi_app.include_router(api_router, prefix=settings.api_prefix)

    @fastapi_app.get("/health", tags=["health"])
    def health() -> dict:
        return {"data": {"status": "ok"}}

    @fastapi_app.on_event("startup")
    def run_migrations() -> None:
        # Joue les migrations Alembic jusqu'à head au démarrage, uniquement si
        # auto_migrate est activé (prod/docker). Off par défaut => dev/tests intacts.
        if not settings.auto_migrate:
            return
        try:
            from alembic import command
            from alembic.config import Config

            from app.db.session import get_engine

            ini_path = Path(__file__).resolve().parent.parent / "alembic.ini"
            cfg = Config(str(ini_path))
            # Partage la connexion engine pour cibler la base configurée.
            with get_engine().connect() as connection:
                cfg.attributes["connection"] = connection
                command.upgrade(cfg, "head")
        except Exception as exc:  # pragma: no cover - ne doit jamais bloquer le démarrage
            logger.warning("Unable to run Alembic migrations: %s", exc)

    @fastapi_app.on_event("startup")
    def ensure_local_demo_accounts() -> None:
        if not settings.demo_enabled:
            return
        try:
            with get_session_factory()() as db:
                ensure_demo_accounts(db, settings)
        except Exception as exc:  # pragma: no cover - startup must still expose /health for diagnostics
            logger.warning("Unable to ensure demo accounts: %s", exc)

    # Manual OpenAPI endpoint that gracefully handles schema generation errors
    @fastapi_app.get(f"{settings.api_prefix}/openapi.json", include_in_schema=False)
    def get_openapi_schema():
        try:
            logger.info("Generating OpenAPI schema...")
            if fastapi_app.openapi_schema:
                logger.info("Using cached OpenAPI schema")
                return JSONResponse(fastapi_app.openapi_schema)

            logger.info("Building new OpenAPI schema from routes")
            openapi_schema = get_openapi(
                title=fastapi_app.title,
                version=fastapi_app.version,
                description=fastapi_app.description,
                routes=fastapi_app.routes,
            )
            fastapi_app.openapi_schema = openapi_schema
            logger.info("OpenAPI schema generated successfully")
            return JSONResponse(openapi_schema)
        except Exception as e:
            logger.error(f"OpenAPI schema generation failed: {type(e).__name__}: {str(e)[:200]}", exc_info=False)
            # Return minimal valid OpenAPI schema on error
            minimal_schema = {
                "openapi": "3.1.0",
                "info": {
                    "title": fastapi_app.title or "API",
                    "version": fastapi_app.version or "1.0.0",
                    "description": fastapi_app.description or "API Documentation",
                },
                "paths": {
                    "/health": {
                        "get": {
                            "summary": "Health Check",
                            "tags": ["health"],
                            "responses": {
                                "200": {
                                    "description": "OK",
                                }
                            },
                        }
                    },
                    f"{settings.api_prefix}/openapi.json": {
                        "get": {
                            "summary": "OpenAPI Schema",
                            "tags": ["openapi"],
                            "responses": {
                                "200": {
                                    "description": "OpenAPI schema (minimal due to schema generation error)",
                                }
                            },
                        }
                    }
                },
            }
            logger.warning("Returning minimal OpenAPI schema due to generation error")
            return JSONResponse(minimal_schema, status_code=200)

    # Manual Swagger UI page
    @fastapi_app.get(f"{settings.api_prefix}/docs", include_in_schema=False)
    def swagger_ui_page():
        return get_swagger_ui_html(
            openapi_url=f"{settings.api_prefix}/openapi.json",
            title=f"{fastapi_app.title} - Swagger UI",
        )

    @fastapi_app.get(f"{settings.api_prefix}/redoc", include_in_schema=False)
    def redoc_page():
        return get_redoc_html(
            openapi_url=f"{settings.api_prefix}/openapi.json",
            title=f"{fastapi_app.title} - ReDoc",
        )

    return fastapi_app


app = create_app()
