from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

InspectionStatus = Literal[
    "rascunho",
    "notificacao_gerada",
    "enviada",
    "aguardando_regularizacao",
    "regularizada",
    "reincidente",
    "arquivada",
]

SuggestionConfidence = Literal["high", "medium", "low"]


class IrregularityRuleBase(BaseModel):
    category: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    base_normativa: str | None = Field(default=None, max_length=300)
    origem_normativa: str | None = Field(default=None, max_length=200)
    notification_template: str | None = None
    is_active: bool = True


class IrregularityRuleCreate(IrregularityRuleBase):
    pass


class IrregularityRuleUpdate(BaseModel):
    category: str | None = Field(default=None, min_length=1, max_length=80)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    base_normativa: str | None = Field(default=None, max_length=300)
    origem_normativa: str | None = Field(default=None, max_length=200)
    notification_template: str | None = None
    is_active: bool | None = None


class IrregularityRuleRead(IrregularityRuleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_id: str
    organization_id: int | None = None
    created_at: datetime
    updated_at: datetime


class InspectionItemInput(BaseModel):
    irregularity_rule_id: int
    note: str | None = None


class InspectionItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    irregularity_rule_id: int | None = None
    rule_title_snapshot: str
    rule_category_snapshot: str
    rule_base_normativa_snapshot: str | None = None
    note: str | None = None


class InspectionCreate(BaseModel):
    unit_id: int
    responsible_user_id: int | None = None
    inspected_at: datetime | None = None
    observations: str | None = None
    items: list[InspectionItemInput] = Field(default_factory=list)


class InspectionUpdate(BaseModel):
    responsible_user_id: int | None = None
    inspected_at: datetime | None = None
    observations: str | None = None
    items: list[InspectionItemInput] | None = None


class InspectionStatusUpdate(BaseModel):
    status: InspectionStatus


class InspectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_id: str
    unit_id: int
    unit_snapshot_label: str
    responsible_user_id: int | None = None
    status: InspectionStatus
    inspected_at: datetime
    observations: str | None = None
    items: list[InspectionItemRead] = Field(default_factory=list)
    photo_count: int = 0
    created_at: datetime
    updated_at: datetime


class InspectionPhotoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_id: str
    original_filename: str
    content_type: str
    size_bytes: int
    checksum_sha256: str
    uploaded_by_id: int | None = None
    created_at: datetime


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_id: str
    inspection_id: int
    subject: str
    body_text: str
    recipient_summary: str | None = None
    photo_count: int
    generated_by_id: int | None = None
    created_at: datetime


class AiSuggestionItem(BaseModel):
    irregularity_rule_id: int
    confidence: SuggestionConfidence
    reasoning: str


class AiSuggestionResponse(BaseModel):
    suggestions: list[AiSuggestionItem]
