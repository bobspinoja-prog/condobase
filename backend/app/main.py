from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from sqlalchemy import inspect, text
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

import app.models  # noqa: F401 - registers SQLAlchemy models
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.logging import configure_logging
from app.presentation.middleware.rate_limit import RateLimitMiddleware
from app.presentation.middleware.request_context import RequestContextMiddleware
from app.presentation.middleware.security import SecurityHeadersMiddleware
from app.routers import (
    audit,
    auth,
    backups,
    condominiums,
    dashboard,
    exports,
    imports,
    inspections,
    irregularity_rules,
    organizations,
    permissions,
    setup,
    units,
    users,
)
from app.utils.bootstrap import ensure_default_admin, ensure_default_irregularity_rules, ensure_demo_data
from app.utils.errors import AppError, app_error_handler, unhandled_exception_handler, validation_error_handler

configure_logging()
settings.validate_production_ready()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
        _ensure_sqlite_condominium_columns()

    db = SessionLocal()
    try:
        if settings.enable_dev_default_admin:
            ensure_default_admin(db)
        ensure_default_irregularity_rules(db)
        if settings.enable_dev_default_admin and settings.seed_demo_data:
            ensure_demo_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.api_version,
    description="API central do CondoBase para desktop, web e mobile.",
    lifespan=lifespan,
)

app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

cors_origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
allowed_hosts = [host.strip() for host in settings.allowed_hosts.split(",") if host.strip()]
if allowed_hosts and allowed_hosts != ["*"]:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
if settings.security_headers_enabled:
    app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestContextMiddleware)

app.include_router(auth.router)
app.include_router(setup.router)
app.include_router(users.router)
app.include_router(permissions.router)
app.include_router(organizations.router)
app.include_router(condominiums.router)
app.include_router(units.router)
app.include_router(dashboard.router)
app.include_router(audit.router)
app.include_router(imports.router)
app.include_router(exports.router)
app.include_router(backups.router)
app.include_router(irregularity_rules.router)
app.include_router(inspections.router)


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


def _ensure_sqlite_condominium_columns() -> None:
    if engine.dialect.name != "sqlite":
        return
    inspector = inspect(engine)
    if "condominiums" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("condominiums")}
    additions = {
        "address": "ALTER TABLE condominiums ADD COLUMN address VARCHAR(200)",
        "city": "ALTER TABLE condominiums ADD COLUMN city VARCHAR(100)",
        "state": "ALTER TABLE condominiums ADD COLUMN state VARCHAR(2)",
        "zip_code": "ALTER TABLE condominiums ADD COLUMN zip_code VARCHAR(20)",
        "phone": "ALTER TABLE condominiums ADD COLUMN phone VARCHAR(40)",
        "email": "ALTER TABLE condominiums ADD COLUMN email VARCHAR(255)",
        "notes": "ALTER TABLE condominiums ADD COLUMN notes TEXT",
    }
    with engine.begin() as connection:
        for column, statement in additions.items():
            if column not in existing:
                connection.execute(text(statement))
        connection.execute(text("CREATE INDEX IF NOT EXISTS ix_condominiums_city ON condominiums (city)"))
        connection.execute(text("CREATE INDEX IF NOT EXISTS ix_condominiums_state ON condominiums (state)"))
        connection.execute(text("CREATE INDEX IF NOT EXISTS ix_condominiums_is_active ON condominiums (is_active)"))
