from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self, skip: int = 0, limit: int = 100, organization_id: int | None = None) -> list[User]:
        statement = select(User).order_by(User.name).offset(skip).limit(limit)
        if organization_id is not None:
            statement = statement.where(User.organization_id == organization_id)
        return list(self.db.scalars(statement).all())

    def get(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(User.email == email.casefold())
        return self.db.scalar(statement)

    def has_users(self) -> bool:
        return self.db.scalar(select(User.id).limit(1)) is not None

    def has_admin(self) -> bool:
        statement = select(User.id).where(User.role == "admin", User.is_active.is_(True)).limit(1)
        return self.db.scalar(statement) is not None

    def create(self, data: dict) -> User:
        user = User(**data)
        self.db.add(user)
        self.db.flush()
        return user

    def update(self, user: User, data: dict) -> User:
        for key, value in data.items():
            setattr(user, key, value)
        self.db.flush()
        return user

    def soft_delete(self, user: User) -> User:
        user.is_active = False
        self.db.flush()
        return user
