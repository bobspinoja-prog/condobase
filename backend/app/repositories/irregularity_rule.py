from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.irregularity_rule import IrregularityRule


class IrregularityRuleRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(
        self,
        active_only: bool = True,
        category: str | None = None,
        organization_id: int | None = None,
        skip: int = 0,
        limit: int = 200,
    ) -> list[IrregularityRule]:
        statement = select(IrregularityRule).order_by(IrregularityRule.category, IrregularityRule.title).offset(skip).limit(limit)
        if active_only:
            statement = statement.where(IrregularityRule.is_active.is_(True))
        if category:
            statement = statement.where(IrregularityRule.category == category)
        if organization_id is not None:
            # Rules with organization_id=None are shared/global defaults seeded once
            # for every org (see ensure_default_irregularity_rules) - a strict `==`
            # here would silently hide them (SQL NULL = value is never true), so they
            # must stay visible to every org alongside that org's own rules.
            statement = statement.where(
                or_(IrregularityRule.organization_id == organization_id, IrregularityRule.organization_id.is_(None))
            )
        return list(self.db.scalars(statement).all())

    def get(self, rule_id: int) -> IrregularityRule | None:
        return self.db.scalar(select(IrregularityRule).where(IrregularityRule.id == rule_id))

    def create(self, data: dict) -> IrregularityRule:
        rule = IrregularityRule(**data)
        self.db.add(rule)
        self.db.flush()
        return rule

    def update(self, rule: IrregularityRule, data: dict) -> IrregularityRule:
        for key, value in data.items():
            setattr(rule, key, value)
        self.db.flush()
        return rule

    def deactivate(self, rule: IrregularityRule) -> IrregularityRule:
        rule.is_active = False
        self.db.flush()
        return rule
