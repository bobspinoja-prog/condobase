from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

OL_MAIL_ITEM = 0


class OutlookUnavailableError(Exception):
    """Raised when pywin32/Outlook COM isn't available on this machine."""


class OutlookService:
    """Creates an Outlook draft for human review - never sends automatically."""

    def create_draft(
        self,
        recipients: str,
        subject: str,
        body: str,
        attachment_paths: list[Path] | None = None,
    ) -> None:
        try:
            import win32com.client
        except ImportError as exc:
            raise OutlookUnavailableError(
                "O pywin32 nao esta instalado. O rascunho no Outlook nao pode ser criado."
            ) from exc

        try:
            outlook = win32com.client.Dispatch("Outlook.Application")
        except Exception as exc:  # pywin32 raises a generic com_error here
            raise OutlookUnavailableError(
                "Nao foi possivel conectar ao Microsoft Outlook. Verifique se ele esta instalado e configurado."
            ) from exc

        mail = outlook.CreateItem(OL_MAIL_ITEM)
        mail.To = recipients
        mail.Subject = subject
        mail.Body = body

        for path in attachment_paths or []:
            if path.exists():
                mail.Attachments.Add(str(path))
            else:
                logger.warning("Anexo nao encontrado ao montar rascunho Outlook: %s", path)

        mail.Display()

    @staticmethod
    def resolve_recipients(unit: dict) -> str:
        addresses = []
        email = unit.get("email")
        if email:
            addresses.append(str(email))
        return "; ".join(addresses)
