from __future__ import annotations

import customtkinter as ctk

from app.services.inspection_service import InspectionService
from app.services.unit_service import UnitService
from app.session import SessionManager
from app.ui import theme
from app.ui.components import FloatingCard, MacWindowDots, StatusBadge
from app.ui.dialogs import center_window, show_error
from app.ui.inspection_form import InspectionFormDialog
from app.utils.errors import DesktopApiError

STATUS_VALUES = (
    "rascunho",
    "notificacao_gerada",
    "enviada",
    "aguardando_regularizacao",
    "regularizada",
    "reincidente",
    "arquivada",
)


class InspectionsDialog(ctk.CTkToplevel):
    """Cross-unit fiscalizacao browser - filter by status, open any inspection."""

    def __init__(
        self,
        master,
        inspection_service: InspectionService,
        unit_service: UnitService,
        session: SessionManager,
    ) -> None:
        super().__init__(master)
        self.inspection_service = inspection_service
        self.unit_service = unit_service
        self.session = session
        self.status_var = ctk.StringVar(value="Todos")

        self.title("Fiscalizacoes")
        self.configure(fg_color=theme.BG)
        center_window(self, 900, 680)
        self.minsize(760, 560)
        self.transient(master)
        self.grab_set()
        self._build()
        self.refresh()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self, fg_color=theme.BG)
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 12))
        header.grid_columnconfigure(0, weight=1)
        MacWindowDots(header).grid(row=0, column=0, sticky="w", pady=(0, 12))
        ctk.CTkLabel(header, text="Fiscalizacoes", text_color=theme.TEXT, font=theme.title_font(25, "bold")).grid(
            row=1, column=0, sticky="w"
        )

        filters = FloatingCard(self)
        filters.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 12))
        status_combo = ctk.CTkComboBox(
            filters,
            values=["Todos", *STATUS_VALUES],
            variable=self.status_var,
            command=lambda _value: self.refresh(),
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
            text_color=theme.TEXT,
            font=theme.font(12),
            corner_radius=theme.RADIUS_LG,
        )
        status_combo.grid(row=0, column=0, sticky="w", padx=14, pady=14)

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color=theme.BG)
        self.list_frame.grid(row=2, column=0, sticky="nsew", padx=24, pady=(0, 20))
        self.list_frame.grid_columnconfigure(0, weight=1)

    def refresh(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        status = None if self.status_var.get() == "Todos" else self.status_var.get()
        try:
            inspections = self.inspection_service.list_inspections(status=status)
        except DesktopApiError as exc:
            show_error("Fiscalizacoes", exc.message)
            return

        if not inspections:
            ctk.CTkLabel(
                self.list_frame, text="Nenhuma fiscalizacao encontrada.", text_color=theme.MUTED, font=theme.font(12)
            ).grid(row=0, column=0, sticky="w", pady=8)
            return

        for row, inspection in enumerate(inspections):
            self._row(inspection).grid(row=row, column=0, sticky="ew", pady=(0, 8))

    def _row(self, inspection: dict) -> ctk.CTkFrame:
        card = FloatingCard(self.list_frame)
        card.grid_columnconfigure(0, weight=1)
        date_text = (inspection.get("inspected_at") or "")[:10]
        ctk.CTkLabel(
            card, text=inspection.get("unit_snapshot_label", ""), text_color=theme.TEXT, font=theme.font(12, "bold")
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))
        StatusBadge.for_inspection_status(card, inspection.get("status", "rascunho")).grid(
            row=0, column=1, padx=14, pady=(12, 2)
        )
        ctk.CTkLabel(card, text=date_text, text_color=theme.MUTED, font=theme.font(11)).grid(
            row=1, column=0, sticky="w", padx=14, pady=(0, 8)
        )
        ctk.CTkButton(
            card,
            text="Abrir",
            command=lambda item=inspection: self._open(item),
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(11, "bold"),
            height=30,
        ).grid(row=2, column=0, columnspan=2, sticky="w", padx=14, pady=(0, 12))
        return card

    def _open(self, inspection: dict) -> None:
        try:
            unit = self.unit_service.get_unit(inspection["unit_id"])
        except DesktopApiError as exc:
            show_error("Fiscalizacoes", exc.message)
            return
        InspectionFormDialog(self, self.inspection_service, self.session, unit, self.refresh, inspection)
