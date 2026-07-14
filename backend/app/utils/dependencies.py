from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import has_permission
from app.core.security import decode_token
from app.models.user import User
from app.repositories.user import UserRepository
from app.utils.errors import AppError

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

ROLE_ALIASES = {
    "administrador": "admin",
    "admin": "admin",
    "editor": "engenharia",
    "engenheiro": "engenharia",
    "engenharia": "engenharia",
    "obra": "engenharia",
    "obras": "engenharia",
    "setor obras": "engenharia",
    "setor de obras": "engenharia",
    "visualizador": "consulta",
    "viewer": "consulta",
    "consulta": "consulta",
    "funcionario": "consulta",
    "funcionário": "consulta",
    "colaborador": "consulta",
}


def normalize_role(role: str) -> str:
    return ROLE_ALIASES.get(role.strip().casefold(), role)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    try:
        payload = decode_token(token)
    except ValueError as exc:
        raise AppError(401, str(exc), "invalid_token") from exc

    if payload.get("type") != "access":
        raise AppError(401, "Use um token de acesso valido.", "invalid_token_type")

    subject = payload.get("sub")
    if subject is None:
        raise AppError(401, "Token sem usuario associado.", "invalid_token")

    user = UserRepository(db).get(int(subject))
    if user is None or not user.is_active:
        raise AppError(401, "Usuario inativo ou inexistente.", "inactive_user")
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    normalized_allowed = {normalize_role(role) for role in allowed_roles}

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if normalize_role(current_user.role) not in normalized_allowed:
            raise AppError(403, "Permissão insuficiente para esta operação.", "forbidden")
        return current_user

    return dependency


def require_permissions(*required_permissions: str) -> Callable[[User], User]:
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        missing = [permission for permission in required_permissions if not has_permission(current_user, permission)]
        if missing:
            raise AppError(403, "Permissão insuficiente para esta operação.", "forbidden")
        return current_user

    return dependency


def client_ip(request: Request) -> str | None:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None
