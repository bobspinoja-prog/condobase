from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.core.permissions import default_permissions_for_role, validate_permission_codes
from app.models.user import User
from app.models.user_permission import UserPermission
from app.repositories.organization import OrganizationRepository
from app.repositories.user import UserRepository
from app.schemas.permission import UserPermissionsUpdate
from app.schemas.user import UserCreate, UserUpdate
from app.services.audit_service import AuditService
from app.utils.errors import AppError


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = UserRepository(db)
        self.organizations = OrganizationRepository(db)
        self.audit = AuditService(db)

    def list_users(self, current_user: User, skip: int = 0, limit: int = 100) -> list[User]:
        return self.repository.list(skip=skip, limit=limit, organization_id=current_user.organization_id)

    def get_user(self, user_id: int, current_user: User) -> User:
        user = self.repository.get(user_id)
        if user is None:
            raise AppError(404, "Usuario nao encontrado.", "user_not_found")
        self._ensure_same_scope(user, current_user)
        return user

    def create_user(self, payload: UserCreate, current_user: User, ip_address: str | None = None) -> User:
        email = payload.email.casefold()
        if self.repository.get_by_email(email):
            raise AppError(409, "Ja existe um usuario com este e-mail.", "duplicate_user")

        requested_permissions = payload.permissions
        data = payload.model_dump(exclude={"password", "permissions"})
        data["email"] = email
        data["organization_id"] = self._resolve_organization_id(data.get("organization_id"), current_user)
        data["hashed_password"] = hash_password(payload.password)

        try:
            user = self.repository.create(data)
            if requested_permissions is not None:
                self._apply_permission_selection(user, requested_permissions)
            self.audit.log(
                "create",
                "user",
                user.id,
                current_user,
                {
                    "after": self.audit.snapshot(user, exclude={"hashed_password"}),
                    "permissions": user.permissions,
                },
                ip_address,
            )
            self.db.commit()
            self.db.refresh(user)
            return user
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(409, "Ja existe um usuario com este e-mail.", "duplicate_user") from exc

    def update_user(
        self,
        user_id: int,
        payload: UserUpdate,
        current_user: User,
        ip_address: str | None = None,
    ) -> User:
        user = self.repository.get(user_id)
        if user is None:
            raise AppError(404, "Usuario nao encontrado.", "user_not_found")
        self._ensure_same_scope(user, current_user)

        before = self.audit.snapshot(user, exclude={"hashed_password"})
        before_permissions = list(user.permissions)
        data = payload.model_dump(exclude_unset=True)
        requested_permissions = data.pop("permissions", None)
        password = data.pop("password", None)
        role_changed = "role" in data and data["role"] != user.role
        if "organization_id" in data:
            data["organization_id"] = self._resolve_organization_id(data["organization_id"], current_user)
        if "email" in data and data["email"] is not None:
            data["email"] = data["email"].casefold()
            existing = self.repository.get_by_email(data["email"])
            if existing and existing.id != user.id:
                raise AppError(409, "Ja existe um usuario com este e-mail.", "duplicate_user")
        if password:
            data["hashed_password"] = hash_password(password)

        try:
            updated = self.repository.update(user, data)
            if requested_permissions is not None:
                self._apply_permission_selection(updated, requested_permissions)
            elif role_changed:
                self._clear_permission_overrides(updated)
            after_permissions = list(updated.permissions)
            self.audit.log(
                "update",
                "user",
                updated.id,
                current_user,
                {
                    "before": before,
                    "after": self.audit.snapshot(updated, exclude={"hashed_password"}),
                    "before_permissions": before_permissions,
                    "after_permissions": after_permissions,
                    "changed_fields": self.audit.changed_fields(
                        before,
                        self.audit.snapshot(updated, exclude={"hashed_password"}),
                    ),
                },
                ip_address,
            )
            self.db.commit()
            self.db.refresh(updated)
            return updated
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(409, "Ja existe um usuario com este e-mail.", "duplicate_user") from exc

    def delete_user(self, user_id: int, current_user: User, ip_address: str | None = None) -> None:
        user = self.repository.get(user_id)
        if user is None:
            raise AppError(404, "Usuario nao encontrado.", "user_not_found")
        self._ensure_same_scope(user, current_user)
        if user.id == current_user.id:
            raise AppError(400, "Nao e permitido desativar o proprio usuario autenticado.", "self_delete")

        before = self.audit.snapshot(user, exclude={"hashed_password"})
        self.repository.soft_delete(user)
        after = self.audit.snapshot(user, exclude={"hashed_password"})
        self.audit.log(
            "delete",
            "user",
            user.id,
            current_user,
            {
                "before": before,
                "after": after,
                "changed_fields": self.audit.changed_fields(before, after),
            },
            ip_address,
        )
        self.db.commit()

    def update_status(
        self,
        user_id: int,
        is_active: bool,
        current_user: User,
        ip_address: str | None = None,
    ) -> User:
        if user_id == current_user.id and not is_active:
            raise AppError(400, "Nao e permitido desativar o proprio usuario autenticado.", "self_delete")
        return self.update_user(
            user_id,
            UserUpdate(is_active=is_active),
            current_user,
            ip_address,
        )

    def get_permissions(self, user_id: int, current_user: User) -> list[str]:
        user = self.get_user(user_id, current_user)
        return list(user.permissions)

    def update_permissions(
        self,
        user_id: int,
        payload: UserPermissionsUpdate,
        current_user: User,
        ip_address: str | None = None,
    ) -> User:
        user = self.get_user(user_id, current_user)
        before_permissions = list(user.permissions)
        self._apply_permission_selection(user, payload.permissions)
        after_permissions = list(user.permissions)
        self.audit.log(
            "update_permissions",
            "user",
            user.id,
            current_user,
            {
                "before_permissions": before_permissions,
                "after_permissions": after_permissions,
            },
            ip_address,
        )
        self.db.commit()
        self.db.refresh(user)
        return user

    def _resolve_organization_id(self, requested_id: int | None, current_user: User) -> int | None:
        if current_user.organization_id is not None:
            if requested_id is not None and requested_id != current_user.organization_id:
                raise AppError(403, "Nao e permitido gerenciar usuarios de outra organizacao.", "forbidden_scope")
            return current_user.organization_id
        if requested_id is None:
            organization = self.organizations.first_active()
            return organization.id if organization else None
        organization = self.organizations.get(requested_id)
        if organization is None or not organization.is_active:
            raise AppError(404, "Organizacao nao encontrada ou inativa.", "organization_not_found")
        return organization.id

    @staticmethod
    def _ensure_same_scope(user: User, current_user: User) -> None:
        if current_user.organization_id is not None and user.organization_id != current_user.organization_id:
            raise AppError(403, "Nao e permitido gerenciar usuarios de outra organizacao.", "forbidden_scope")

    def _apply_permission_selection(self, user: User, permissions: list[str]) -> None:
        desired = validate_permission_codes(permissions)
        if user.role == "admin":
            self._clear_permission_overrides(user)
            return

        defaults = default_permissions_for_role(user.role)
        user.permission_overrides.clear()
        for code in sorted(defaults | desired):
            if (code in desired) != (code in defaults):
                user.permission_overrides.append(UserPermission(permission=code, allowed=code in desired))
        self.db.flush()

    def _clear_permission_overrides(self, user: User) -> None:
        user.permission_overrides.clear()
        self.db.flush()
