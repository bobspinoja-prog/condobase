from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.inspection import Inspection
from app.models.inspection_photo import InspectionPhoto
from app.models.irregularity_rule import IrregularityRule
from app.models.user import User
from app.repositories.inspection_photo import InspectionPhotoRepository
from app.repositories.irregularity_rule import IrregularityRuleRepository
from app.services.audit_service import AuditService
from app.services.inspection_service import InspectionService
from app.utils.errors import AppError

MAX_PHOTOS_PER_SUGGESTION = 6

_SUGGESTION_SCHEMA = {
    "type": "object",
    "properties": {
        "suggestions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "irregularity_rule_id": {"type": "integer"},
                    "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
                    "reasoning": {"type": "string"},
                },
                "required": ["irregularity_rule_id", "confidence", "reasoning"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["suggestions"],
    "additionalProperties": False,
}


class AiSuggestionService:
    """Optional, opt-in AI photo-suggestion for irregularities.

    Suggestions never auto-apply - the fiscal always reviews and confirms
    before anything is saved as a real inspection item, and this is audited
    as a distinct 'ai_suggest_irregularities' event from the fiscal's actual
    confirmed selection, so the two are never conflated for legal purposes.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.inspections = InspectionService(db)
        self.photos = InspectionPhotoRepository(db)
        self.rules = IrregularityRuleRepository(db)
        self.audit = AuditService(db)
        self.media_dir = Path(settings.inspection_media_dir)

    def suggest(self, inspection_id: int, current_user: User, ip_address: str | None = None) -> list[dict[str, Any]]:
        if not settings.ai_suggestions_enabled or not settings.anthropic_api_key:
            raise AppError(503, "Sugestao por IA nao esta habilitada neste servidor.", "ai_suggestions_disabled")

        inspection = self.inspections.get_inspection(inspection_id, current_user)
        photo_rows = self.photos.list_for_inspection(inspection_id)[:MAX_PHOTOS_PER_SUGGESTION]
        if not photo_rows:
            raise AppError(400, "Anexe ao menos uma foto antes de pedir sugestao por IA.", "no_photos")

        rules = self.rules.list(active_only=True, organization_id=current_user.organization_id)
        if not rules:
            raise AppError(400, "Nenhuma regra de irregularidade cadastrada.", "no_rules")

        content = self._build_image_blocks(photo_rows)
        content.append({"type": "text", "text": self._build_prompt(inspection, rules)})

        suggestions = self._call_claude(content, {rule.id for rule in rules})

        self.audit.log(
            "ai_suggest_irregularities",
            "inspection",
            inspection_id,
            current_user,
            {
                "suggested_rule_ids": [item["irregularity_rule_id"] for item in suggestions],
                "photo_count": len(photo_rows),
                "model": settings.ai_suggestion_model,
            },
            ip_address,
        )
        self.db.commit()
        return suggestions

    def _build_image_blocks(self, photo_rows: list[InspectionPhoto]) -> list[dict[str, Any]]:
        blocks: list[dict[str, Any]] = []
        for photo in photo_rows:
            path = self.media_dir / photo.storage_path
            if not path.exists():
                continue
            data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")
            blocks.append(
                {"type": "image", "source": {"type": "base64", "media_type": photo.content_type, "data": data}}
            )
        return blocks

    @staticmethod
    def _build_prompt(inspection: Inspection, rules: list[IrregularityRule]) -> str:
        catalog = "\n".join(
            f"- id={rule.id}: [{rule.category}] {rule.title} - {rule.description or ''}" for rule in rules
        )
        return (
            "Voce esta ajudando um fiscal de condominio a revisar fotos de uma fiscalizacao. "
            "Analise as fotos anexadas e sugira quais das regras de irregularidade abaixo podem se aplicar. "
            "Isto e apenas uma sugestao: o fiscal sempre confirma ou descarta manualmente antes de salvar. "
            "Nao sugira regras fora da lista abaixo.\n\n"
            f"Regras disponiveis:\n{catalog}\n\n"
            f"Unidade: {inspection.unit_snapshot_label}\n\n"
            "Responda apenas com as regras que tem indicios visuais razoaveis nas fotos."
        )

    @staticmethod
    def _call_claude(content: list[dict[str, Any]], valid_rule_ids: set[int]) -> list[dict[str, Any]]:
        try:
            import anthropic
        except ImportError as exc:
            raise AppError(503, "Biblioteca de IA nao instalada no servidor.", "ai_suggestions_unavailable") from exc

        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        try:
            response = client.messages.create(
                model=settings.ai_suggestion_model,
                max_tokens=2048,
                messages=[{"role": "user", "content": content}],
                output_config={"format": {"type": "json_schema", "schema": _SUGGESTION_SCHEMA}},
            )
        except anthropic.APIStatusError as exc:
            raise AppError(502, "Falha ao consultar o servico de IA.", "ai_suggestion_failed") from exc
        except anthropic.APIConnectionError as exc:
            raise AppError(502, "Nao foi possivel conectar ao servico de IA.", "ai_suggestion_unreachable") from exc

        if response.stop_reason == "refusal":
            raise AppError(502, "O servico de IA recusou a solicitacao.", "ai_suggestion_refused")

        text = next((block.text for block in response.content if block.type == "text"), "{}")
        data = json.loads(text)
        suggestions = data.get("suggestions", [])
        return [item for item in suggestions if item.get("irregularity_rule_id") in valid_rule_ids]
