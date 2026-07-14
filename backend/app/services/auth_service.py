from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    refresh_token_expires_at,
    token_hash,
    verify_password,
)
from app.models.user import User
from app.repositories.organization import OrganizationRepository
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import FirstAdminCreate
from app.services.audit_service import AuditService
from app.utils.errors import AppError


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = UserRepository(db)
        self.organizations = OrganizationRepository(db)
        self.refresh_tokens = RefreshTokenRepository(db)
        self.audit = AuditService(db)

    def bootstrap_status(self) -> dict[str, bool]:
        admin_exists = self.repository.has_admin()
        return {"admin_exists": admin_exists, "can_create_first_admin": not admin_exists}

    def create_first_admin(self, payload: FirstAdminCreate, ip_address: str | None = None) -> User:
        if self.repository.has_admin():
            raise AppError(403, "O primeiro administrador já foi criado.", "bootstrap_locked")

        email = payload.email.casefold()
        if self.repository.get_by_email(email):
            raise AppError(409, "Já existe um usuário com este e-mail.", "duplicate_user")

        organization_name = payload.organization_name.strip()
        organization = self.organizations.get_by_name(organization_name)

        try:
            if organization is None:
                organization = self.organizations.create(
                    {
                        "name": organization_name,
                        "description": payload.organization_description,
                        "is_active": True,
                    }
                )

            admin = self.repository.create(
                {
                    "organization_id": organization.id,
                    "name": payload.name.strip(),
                    "email": email,
                    "hashed_password": hash_password(payload.password),
                    "role": "admin",
                    "is_active": True,
                }
            )
            self.audit.log(
                "bootstrap_admin",
                "user",
                admin.id,
                admin,
                {
                    "organization_id": organization.id,
                    "email": admin.email,
                },
                ip_address,
            )
            self.db.commit()
            self.db.refresh(admin)
            return admin
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(409, "Não foi possível criar o primeiro administrador.", "bootstrap_conflict") from exc

    def login(
        self,
        email: str,
        password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> dict[str, str]:
        user = self.repository.get_by_email(email.casefold())
        password_hash = user.hashed_password if user is not None else DUMMY_PASSWORD_HASH
        password_valid = verify_password(password, password_hash)
        if user is None or not user.is_active or not password_valid:
            self.audit.log(
                "login_failed",
                "auth",
                None,
                None,
                {"email": email.casefold(), "reason": "invalid_credentials"},
                ip_address,
                result="failure",
            )
            self.db.commit()
            raise AppError(401, "E-mail ou senha inválidos.", "invalid_credentials")

        user.last_login_at = datetime.now(UTC)
        self.audit.log("login", "auth", user.id, user, {"email": user.email}, ip_address)
        tokens = self._tokens_for(user, ip_address, user_agent)
        self.db.commit()
        self.db.refresh(user)
        return tokens

    def refresh(
        self,
        refresh_token: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> dict[str, str]:
        try:
            payload = decode_token(refresh_token)
        except ValueError as exc:
            raise AppError(401, str(exc), "invalid_token") from exc
        if payload.get("type") != "refresh":
            raise AppError(401, "Use um refresh token válido.", "invalid_token_type")

        user_id = payload.get("sub")
        if user_id is None:
            raise AppError(401, "Token sem usuário associado.", "invalid_token")

        stored_token = self.refresh_tokens.get_by_hash(token_hash(refresh_token))
        if stored_token is None or stored_token.revoked_at is not None:
            raise AppError(401, "Sessão expirada ou revogada.", "refresh_token_revoked")
        expires_at = stored_token.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= datetime.now(UTC):
            self.refresh_tokens.revoke(stored_token)
            self.db.commit()
            raise AppError(401, "Sessão expirada.", "refresh_token_expired")

        user = self.repository.get(int(user_id))
        if user is None or not user.is_active:
            raise AppError(401, "Usuário inativo ou inexistente.", "inactive_user")
        if stored_token.user_id != user.id:
            raise AppError(401, "Token não pertence ao usuário informado.", "invalid_token")

        self.refresh_tokens.revoke(stored_token)
        tokens = self._tokens_for(user, ip_address, user_agent)
        self.audit.log("refresh", "auth", user.id, user, {"email": user.email}, ip_address)
        self.db.commit()
        return tokens

    def logout(
        self,
        current_user: User,
        refresh_token: str | None = None,
        all_sessions: bool = False,
        ip_address: str | None = None,
    ) -> None:
        revoked = 0
        if all_sessions:
            revoked = self.refresh_tokens.revoke_active_for_user(current_user.id)
        elif refresh_token:
            stored_token = self.refresh_tokens.get_by_hash(token_hash(refresh_token))
            if stored_token and stored_token.user_id == current_user.id and stored_token.revoked_at is None:
                self.refresh_tokens.revoke(stored_token)
                revoked = 1
        self.audit.log("logout", "auth", current_user.id, current_user, {"revoked_sessions": revoked}, ip_address)
        self.db.commit()

    def _tokens_for(
        self,
        user: User,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> dict[str, str]:
        subject = str(user.id)
        refresh_token = create_refresh_token(subject, user.role)
        self.refresh_tokens.create(
            {
                "user_id": user.id,
                "token_hash": token_hash(refresh_token),
                "ip_address": ip_address,
                "user_agent": (user_agent or "")[:255] or None,
                "expires_at": refresh_token_expires_at(),
            }
        )
        return {
            "access_token": create_access_token(subject, user.role),
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }
