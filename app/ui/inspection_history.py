from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from app.services.inspection_service import InspectionService
from app.session import SessionManager
from app.ui import theme
from app.ui.components import ActionButton, FloatingCard, StatusBadge
from app.ui.dialogs import show_error
from app.utils.errors import DesktopApiError


class InspectionHistoryPanel(ctk.CTkFrame):
    """Embeddable panel listing past inspections - used inside the unit detail
    dialog (scoped to one unit) and reusable wherever a unit's history is shown."""

    def __init__(
        self,
        master,
        service: InspectionService,
        session: SessionManager,
        unit_id: int,
        on_open: Callable[[dict | None], None],
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color=theme.BG, **kwargs)
        self.service = service
        self.session = session
        self.unit_id = unit_id
        self.on_open = on_open

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build()
        self.refresh()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header, text="Historico de fiscalizacoes", font=theme.font(13, "bold"), text_color=theme.TEXT
        ).grid(row=0, column=0, sticky="w")
        if self.session.can("inspections.create"):
            ActionButton(header, "Nova fiscalizacao", lambda: self.on_open(None), "primary").grid(
                row=0, column=1, sticky="e"
            )

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color=theme.BG)
        self.list_frame.grid(row=1, column=0, sticky="nsew")
        self.list_frame.grid_columnconfigure(0, weight=1)

    def refresh(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        try:
            inspections = self.service.list_inspections(unit_id=self.unit_id)
        except DesktopApiError as exc:
            show_error("Fiscalizacoes", exc.message)
            return

        if not inspections:
            ctk.CTkLabel(
                self.list_frame,
                text="Nenhuma fiscalizacao registrada para esta unidade.",
                text_color=theme.MUTED,
                font=theme.font(12),
            ).grid(row=0, column=0, sticky="w", pady=8)
            return

        for row, inspection in enumerate(inspections):
            self._row(inspection).grid(row=row, column=0, sticky="ew", pady=(0, 8))

    def _row(self, inspection: dict) -> ctk.CTkFrame:
        card = FloatingCard(self.list_frame)
        card.grid_columnconfigure(0, weight=1)

        date_text = (inspection.get("inspected_at") or "")[:10]
        item_count = len(inspection.get("items") or [])
        ctk.CTkLabel(
            card,
            text=f"{date_text} - {item_count} irregularidade(s)",
            text_color=theme.TEXT,
            font=theme.font(12, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))
        StatusBadge.for_inspection_status(card, inspection.get("status", "rascunho")).grid(
            row=0, column=1, padx=14, pady=(12, 2)
        )
        ctk.CTkButton(
            card,
            text="Abrir",
            command=lambda item=inspection: self.on_open(item),
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(11, "bold"),
            height=30,
        ).grid(row=1, column=0, columnspan=2, sticky="w", padx=14, pady=(0, 12))
        return card
