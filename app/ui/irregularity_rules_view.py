from __future__ import annotations

from typing import Any

import customtkinter as ctk

from app.services.inspection_service import InspectionService
from app.ui import theme
from app.ui.components import ActionButton, FloatingCard, MacWindowDots
from app.ui.dialogs import ask_yes_no, center_window, show_error, show_info
from app.utils.errors import DesktopApiError


class IrregularityRulesDialog(ctk.CTkToplevel):
    def __init__(self, master, service: InspectionService) -> None:
        super().__init__(master)
        self.service = service
        self.records: list[dict[str, Any]] = []
        self.selected_id: int | None = None
        self.entries: dict[str, ctk.CTkEntry | ctk.CTkTextbox] = {}
        self.active_var = ctk.StringVar(value="Ativo")

        self.title("Catalogo de irregularidades")
        self.configure(fg_color=theme.BG)
        center_window(self, 1080, 720)
        self.minsize(940, 640)
        self.transient(master)
        self.grab_set()
        self._build()
        self._refresh()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color=theme.BG)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=24, pady=(22, 12))
        header.grid_columnconfigure(0, weight=1)
        MacWindowDots(header).grid(row=0, column=0, sticky="w", pady=(0, 12))
        ctk.CTkLabel(
            header, text="Catalogo de irregularidades", text_color=theme.TEXT, font=theme.title_font(25, "bold")
        ).grid(row=1, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Regras usadas nas fiscalizacoes. Cada condominio pode ajustar este catalogo.",
            text_color=theme.MUTED,
            font=theme.font(12),
        ).grid(row=2, column=0, sticky="w", pady=(2, 0))

        list_card = FloatingCard(self)
        list_card.grid(row=1, column=0, sticky="nsew", padx=(24, 10), pady=(0, 20))
        list_card.grid_columnconfigure(0, weight=1)
        list_card.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            list_card, text=theme.track("Regras"), text_color=theme.MUTED, font=theme.data_font(10, "bold")
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(18, 8))
        self.list_frame = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self.list_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        actions = ctk.CTkFrame(list_card, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 18))
        ActionButton(actions, "Nova regra", self._new_record, "primary").grid(row=0, column=0, padx=(0, 6))
        ActionButton(actions, "Recarregar", self._refresh).grid(row=0, column=1, padx=6)

        form_card = FloatingCard(self)
        form_card.grid(row=1, column=1, sticky="nsew", padx=(10, 24), pady=(0, 20))
        form_card.grid_columnconfigure((0, 1), weight=1)

        self._entry(form_card, 0, 0, "category", "Categoria *")
        self._entry(form_card, 0, 1, "title", "Titulo *")
        self._entry(form_card, 2, 0, "base_normativa", "Base normativa")
        self._entry(form_card, 2, 1, "origem_normativa", "Origem normativa")

        ctk.CTkLabel(form_card, text="Status", text_color=theme.MUTED, font=theme.font(11)).grid(
            row=4, column=0, sticky="w", padx=18, pady=(0, 4)
        )
        status = ctk.CTkComboBox(
            form_card,
            values=["Ativo", "Inativo"],
            variable=self.active_var,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
            text_color=theme.TEXT,
            font=theme.font(12),
            corner_radius=theme.RADIUS_LG,
        )
        status.grid(row=5, column=0, sticky="ew", padx=18, pady=(0, 14))

        self._textbox(form_card, 4, 1, "description", "Descricao")
        self._textbox(form_card, 6, 0, "notification_template", "Modelo de notificacao (opcional)", columnspan=2, height=110)

        footer = ctk.CTkFrame(form_card, fg_color="transparent")
        footer.grid(row=8, column=0, columnspan=2, sticky="ew", padx=18, pady=(4, 18))
        footer.grid_columnconfigure(0, weight=1)
        ActionButton(footer, "Limpar", self._new_record).grid(row=0, column=0, sticky="w")
        ActionButton(footer, "Desativar", self._deactivate_selected, "danger").grid(row=0, column=1, padx=6)
        ActionButton(footer, "Salvar regra", self._save, "primary").grid(row=0, column=2, padx=(6, 0))

    def _entry(self, master, row: int, column: int, name: str, label: str) -> None:
        ctk.CTkLabel(master, text=label, text_color=theme.MUTED, font=theme.font(11)).grid(
            row=row, column=column, sticky="w", padx=18, pady=(18 if row == 0 else 0, 4)
        )
        entry = ctk.CTkEntry(
            master,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            text_color=theme.TEXT,
            font=theme.font(12),
        )
        entry.grid(row=row + 1, column=column, sticky="ew", padx=18, pady=(0, 14))
        self.entries[name] = entry

    def _textbox(self, master, row: int, column: int, name: str, label: str, columnspan: int = 1, height: int = 80) -> None:
        ctk.CTkLabel(master, text=label, text_color=theme.MUTED, font=theme.font(11)).grid(
            row=row, column=column, columnspan=columnspan, sticky="w", padx=18, pady=(0, 4)
        )
        box = ctk.CTkTextbox(
            master,
            height=height,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS,
            text_color=theme.TEXT,
            font=theme.font(12),
        )
        box.grid(row=row + 1, column=column, columnspan=columnspan, sticky="ew", padx=18, pady=(0, 14))
        self.entries[name] = box

    def _refresh(self) -> None:
        try:
            self.records = self.service.list_rules(active_only=False)
        except DesktopApiError as exc:
            show_error("Irregularidades", exc.message)
            return
        self._render_list()

    def _render_list(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        if not self.records:
            ctk.CTkLabel(
                self.list_frame, text="Nenhuma regra cadastrada.", text_color=theme.MUTED, font=theme.font(12)
            ).grid(row=0, column=0, sticky="w", padx=8, pady=8)
            return
        for row, record in enumerate(self.records):
            active = bool(record.get("is_active", True))
            card = ctk.CTkButton(
                self.list_frame,
                text=f"[{record.get('category', '')}] {record.get('title', '')}\n{'Ativo' if active else 'Inativo'}",
                anchor="w",
                height=62,
                fg_color=theme.PANEL_ALT if record.get("id") != self.selected_id else theme.ACCENT_SOFT,
                hover_color=theme.PANEL_SOFT,
                text_color=theme.TEXT,
                border_color=theme.BORDER,
                border_width=1,
                corner_radius=theme.RADIUS,
                font=theme.font(12),
                command=lambda item=record: self._load_record(item),
            )
            card.grid(row=row, column=0, sticky="ew", padx=4, pady=(0, 8))

    def _new_record(self) -> None:
        self.selected_id = None
        for widget in self.entries.values():
            if isinstance(widget, ctk.CTkTextbox):
                widget.delete("1.0", "end")
            else:
                widget.delete(0, "end")
        self.active_var.set("Ativo")
        self._render_list()

    def _load_record(self, record: dict[str, Any]) -> None:
        self.selected_id = int(record["id"])
        for key, widget in self.entries.items():
            value = str(record.get(key) or "")
            if isinstance(widget, ctk.CTkTextbox):
                widget.delete("1.0", "end")
                widget.insert("1.0", value)
            else:
                widget.delete(0, "end")
                widget.insert(0, value)
        self.active_var.set("Ativo" if record.get("is_active", True) else "Inativo")
        self._render_list()

    def _collect(self) -> dict[str, Any]:
        data: dict[str, Any] = {}
        for key, widget in self.entries.items():
            if isinstance(widget, ctk.CTkTextbox):
                data[key] = widget.get("1.0", "end").strip() or None
            else:
                data[key] = widget.get().strip()
        data["is_active"] = self.active_var.get() == "Ativo"
        return data

    def _save(self) -> None:
        data = self._collect()
        if not data.get("category") or not data.get("title"):
            show_error("Validacao", "Informe categoria e titulo.")
            return
        try:
            if self.selected_id is None:
                saved = self.service.create_rule(data)
                message = "Regra cadastrada com sucesso."
            else:
                saved = self.service.update_rule(self.selected_id, data)
                message = "Regra atualizada com sucesso."
        except DesktopApiError as exc:
            show_error("Irregularidades", exc.message)
            return
        self.selected_id = int(saved["id"])
        self._refresh()
        show_info("CondoBase", message)

    def _deactivate_selected(self) -> None:
        if self.selected_id is None:
            show_error("Selecao", "Selecione uma regra.")
            return
        if not ask_yes_no("Desativar regra", "Deseja desativar esta regra de irregularidade?"):
            return
        try:
            self.service.deactivate_rule(self.selected_id)
        except DesktopApiError as exc:
            show_error("Irregularidades", exc.message)
            return
        self._new_record()
        self._refresh()
        show_info("CondoBase", "Regra desativada.")
