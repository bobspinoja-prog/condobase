from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        statement = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        return self.db.scalar(statement)

    def create(self, data: dict) -> RefreshToken:
        refresh_token = RefreshToken(**data)
        self.db.add(refresh_token)
        self.db.flush()
        return refresh_token

    def revoke(self, refresh_token: RefreshToken) -> RefreshToken:
        refresh_token.revoked_at = datetime.now(UTC)
        self.db.flush()
        return refresh_token

    def revoke_active_for_user(self, user_id: int) -> int:
        tokens = self.db.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
        ).all()
        now = datetime.now(UTC)
        for token in tokens:
            token.revoked_at = now
        self.db.flush()
        return len(tokens)
