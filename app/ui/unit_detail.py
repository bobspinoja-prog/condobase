from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from app.models import Unit
from app.services.audit_service import AuditService
from app.services.inspection_service import InspectionService
from app.session import SessionManager
from app.ui import theme
from app.ui.components import FloatingCard, MacWindowDots, StatusBadge
from app.ui.dialogs import center_window, show_error
from app.ui.inspection_form import InspectionFormDialog
from app.ui.inspection_history import InspectionHistoryPanel
from app.utils.errors import DesktopApiError


class UnitDetailDialog(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        unit: Unit,
        on_edit: Callable[[], None] | None,
        inspection_service: InspectionService,
        audit_service: AuditService,
        session: SessionManager,
    ) -> None:
        super().__init__(master)
        self.unit = unit
        self.on_edit = on_edit
        self.inspection_service = inspection_service
        self.audit_service = audit_service
        self.session = session

        self.title("Detalhes da unidade")
        self.configure(fg_color=theme.BG)
        center_window(self, 700, 660)
        self.minsize(620, 560)
        self.transient(master)
        self.grab_set()
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color=theme.BG)
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 12))
        header.grid_columnconfigure(0, weight=1)

        MacWindowDots(header).grid(row=0, column=0, sticky="w", pady=(0, 14))

        ctk.CTkLabel(
            header,
            text=f"Quadra {self.unit.block_letter} - Lote {self.unit.lot_number}",
            text_color=theme.TEXT,
            font=theme.title_font(23, "bold"),
        ).grid(row=1, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text=self.unit.condominium,
            text_color=theme.MUTED,
            font=theme.font(12),
        ).grid(row=2, column=0, sticky="w", pady=(2, 0))
        StatusBadge.for_unit_status(header, self.unit.status).grid(row=1, column=1, rowspan=2, sticky="e")

        tabs = ctk.CTkTabview(
            self,
            fg_color=theme.BG,
            segmented_button_fg_color=theme.PANEL,
            segmented_button_selected_color=theme.ACCENT,
            segmented_button_selected_hover_color=theme.ACCENT_HOVER,
            segmented_button_unselected_color=theme.PANEL_ALT,
            segmented_button_unselected_hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS,
        )
        tabs.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 12))
        tabs.add("Dados da unidade")
        tabs.add("Fiscalizacoes")
        tabs.add("Historico")
        tabs.add("Notificacoes")
        for name in ("Dados da unidade", "Fiscalizacoes", "Historico", "Notificacoes"):
            tabs.tab(name).grid_columnconfigure(0, weight=1)
            tabs.tab(name).grid_rowconfigure(0, weight=1)

        scroll = ctk.CTkScrollableFrame(tabs.tab("Dados da unidade"), fg_color=theme.BG)
        scroll.grid(row=0, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)
        sections = [
            ("Identificacao", [("Condominio", self.unit.condominium), ("Quadra", self.unit.block_letter), ("Lote", self.unit.lot_number)]),
            ("Endereco", [("Rua", self.unit.street_name), ("Numero", self.unit.house_number)]),
            ("Pessoas", [("Morador", self.unit.resident_name), ("Proprietario", self.unit.owner_name), ("Locador", self.unit.landlord_name)]),
            ("Contato", [("Telefone", self.unit.phone), ("E-mail", self.unit.email)]),
            ("Controle", [("Status", self.unit.status), ("Criado em", self.unit.created_at), ("Atualizado em", self.unit.updated_at), ("Observacoes", self.unit.notes)]),
        ]
        for row, (title, fields) in enumerate(sections):
            self._section(scroll, title, fields).grid(row=row, column=0, sticky="ew", pady=(0, 10))

        self.inspection_panel = InspectionHistoryPanel(
            tabs.tab("Fiscalizacoes"),
            self.inspection_service,
            self.session,
            self.unit.id or 0,
            self._open_inspection,
        )
        self.inspection_panel.grid(row=0, column=0, sticky="nsew")

        self._build_history_tab(tabs.tab("Historico"))
        self.notifications_tab = tabs.tab("Notificacoes")
        self._build_notifications_tab(self.notifications_tab)

        footer = ctk.CTkFrame(self, fg_color=theme.BG)
        footer.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 20))
        footer.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(
            footer,
            text="Fechar",
            command=self.destroy,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            font=theme.font(12, "bold"),
            height=40,
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=1, padx=8)
        if self.on_edit:
            ctk.CTkButton(
                footer,
                text="Editar",
                command=self._edit,
                fg_color=theme.ACCENT,
                hover_color=theme.ACCENT_HOVER,
                text_color=theme.ON_ACCENT,
                font=theme.font(12, "bold"),
                height=40,
                corner_radius=theme.RADIUS_LG,
            ).grid(row=0, column=2)

    def _section(self, master, title: str, fields: list[tuple[str, str]]) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(
            master,
            fg_color=theme.PANEL,
            border_color=theme.SURFACE_BORDER,
            border_width=1,
            corner_radius=theme.RADIUS,
        )
        frame.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(frame, text=theme.track(title), text_color=theme.MUTED, font=theme.data_font(10, "bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(12, 8)
        )
        ctk.CTkFrame(frame, fg_color=theme.BORDER, height=1).grid(
            row=0, column=1, sticky="ew", padx=(10, 14), pady=(12, 8)
        )
        for index, (label, value) in enumerate(fields, start=1):
            column = 0 if index % 2 else 1
            row = ((index - 1) // 2) + 1
            block = ctk.CTkFrame(frame, fg_color="transparent")
            block.grid(row=row, column=column, sticky="ew", padx=(14, 8) if column == 0 else (8, 14), pady=(0, 12))
            block.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(block, text=label, text_color=theme.MUTED, font=theme.font(11)).grid(row=0, column=0, sticky="w")
            ctk.CTkLabel(
                block,
                text=value or "-",
                text_color=theme.TEXT,
                font=theme.data_font(12) if label in {"Quadra", "Lote", "Numero"} else theme.font(12),
                justify="left",
                wraplength=280,
            ).grid(row=1, column=0, sticky="w", pady=(2, 0))
        return frame

    def _build_history_tab(self, master) -> None:
        master.grid_columnconfigure(0, weight=1)
        master.grid_rowconfigure(0, weight=1)
        if not self.session.can("audit.view"):
            self._empty_message(master, "Voce nao tem permissao para ver o historico de auditoria.")
            return
        try:
            logs = self.audit_service.list_logs(entity_type="unit", entity_id=self.unit.id)
        except DesktopApiError as exc:
            self._empty_message(master, exc.message)
            return
        if not logs:
            self._empty_message(master, "Nenhum registro de auditoria para esta unidade.")
            return

        scroll = ctk.CTkScrollableFrame(master, fg_color=theme.BG)
        scroll.grid(row=0, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)
        for row, log in enumerate(logs):
            card = FloatingCard(scroll)
            card.grid(row=row, column=0, sticky="ew", pady=(0, 8))
            card.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                card,
                text=f"{log.get('action', '')}  -  {(log.get('created_at') or '')[:16].replace('T', ' ')}",
                text_color=theme.TEXT,
                font=theme.font(12, "bold"),
            ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))
            details = log.get("details") or {}
            if details.get("changed_fields"):
                ctk.CTkLabel(
                    card,
                    text="Campos alterados: " + ", ".join(details["changed_fields"]),
                    text_color=theme.MUTED,
                    font=theme.font(11),
                    wraplength=560,
                    justify="left",
                ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 12))

    def _build_notifications_tab(self, master) -> None:
        for child in master.winfo_children():
            child.destroy()
        master.grid_columnconfigure(0, weight=1)
        master.grid_rowconfigure(0, weight=1)
        try:
            notifications = self.inspection_service.list_notifications_for_unit(self.unit.id or 0)
        except DesktopApiError as exc:
            self._empty_message(master, exc.message)
            return
        if not notifications:
            self._empty_message(master, "Nenhuma notificacao gerada para esta unidade.")
            return

        scroll = ctk.CTkScrollableFrame(master, fg_color=theme.BG)
        scroll.grid(row=0, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)
        for row, notification in enumerate(notifications):
            card = FloatingCard(scroll)
            card.grid(row=row, column=0, sticky="ew", pady=(0, 8))
            card.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                card, text=notification.get("subject", ""), text_color=theme.TEXT, font=theme.font(12, "bold")
            ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))
            ctk.CTkLabel(
                card,
                text=(notification.get("created_at") or "")[:16].replace("T", " "),
                text_color=theme.MUTED,
                font=theme.font(11),
            ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 12))

    @staticmethod
    def _empty_message(master, message: str) -> None:
        ctk.CTkLabel(master, text=message, text_color=theme.MUTED, font=theme.font(12)).grid(
            row=0, column=0, sticky="nw", padx=6, pady=6
        )

    def _open_inspection(self, inspection: dict | None) -> None:
        if inspection is None and not self.session.can("inspections.create"):
            show_error("Permissao", "Voce nao tem permissao para criar fiscalizacoes.")
            return
        InspectionFormDialog(
            self, self.inspection_service, self.session, self.unit, self._refresh_inspection_tabs, inspection
        )

    def _refresh_inspection_tabs(self) -> None:
        # Refresh in place rather than destroying/recreating this dialog: this
        # callback fires from InspectionFormDialog, which is a *child* Toplevel of
        # this dialog - destroying the parent while the child is still open would
        # destroy the child out from under the user (Tkinter cascades window
        # destruction to children), closing the form the user is actively using.
        self.inspection_panel.refresh()
        self._build_notifications_tab(self.notifications_tab)

    def _edit(self) -> None:
        self.destroy()
        if self.on_edit:
            self.on_edit()
