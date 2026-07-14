from __future__ import annotations

from collections.abc import Callable
from typing import Any

import customtkinter as ctk

from app.services.condominium_service import CondominiumService
from app.ui import theme
from app.ui.components import ActionButton, FloatingCard, MacWindowDots
from app.ui.dialogs import ask_yes_no, center_window, show_error, show_info
from app.utils.errors import DesktopApiError


class CondominiumsDialog(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        service: CondominiumService,
        on_changed: Callable[[], None] | None = None,
        on_created: Callable[[dict[str, Any]], None] | None = None,
        start_new: bool = False,
        close_on_created: bool = False,
    ) -> None:
        super().__init__(master)
        self.service = service
        self.on_changed = on_changed
        self.on_created = on_created
        self.close_on_created = close_on_created
        self.records: list[dict[str, Any]] = []
        self.selected_id: int | None = None
        self.entries: dict[str, ctk.CTkEntry] = {}
        self.status_var = ctk.StringVar(value="Ativo")
        self.notes: ctk.CTkTextbox | None = None

        self.title("Condominios")
        self.configure(fg_color=theme.BG)
        center_window(self, 1040, 720)
        self.minsize(940, 640)
        self.transient(master)
        self.grab_set()
        self._build()
        self._refresh()
        if start_new:
            self._new_record()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color=theme.BG)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=24, pady=(22, 12))
        header.grid_columnconfigure(0, weight=1)
        MacWindowDots(header).grid(row=0, column=0, sticky="w", pady=(0, 12))
        ctk.CTkLabel(
            header,
            text="Condominios",
            text_color=theme.TEXT,
            font=theme.title_font(25, "bold"),
        ).grid(row=1, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Cadastre condominios antes de criar unidades. Esse e o primeiro passo do fluxo operacional.",
            text_color=theme.MUTED,
            font=theme.font(12),
        ).grid(row=2, column=0, sticky="w", pady=(2, 0))

        list_card = FloatingCard(self, glass=True, tint=theme.ACCENT)
        list_card.grid(row=1, column=0, sticky="nsew", padx=(24, 10), pady=(0, 20))
        list_card.grid_columnconfigure(0, weight=1)
        list_card.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            list_card,
            text=theme.track("Cadastrados"),
            text_color=theme.MUTED,
            font=theme.data_font(10, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(18, 8))
        self.list_frame = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self.list_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        actions = ctk.CTkFrame(list_card, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 18))
        ActionButton(actions, "Novo condominio", self._new_record, "primary").grid(row=0, column=0, padx=(0, 6))
        ActionButton(actions, "Recarregar", self._refresh).grid(row=0, column=1, padx=6)

        form_card = FloatingCard(self, glass=True, tint=theme.PURPLE)
        form_card.grid(row=1, column=1, sticky="nsew", padx=(10, 24), pady=(0, 20))
        form_card.grid_columnconfigure((0, 1), weight=1)

        self._entry(form_card, 0, 0, "name", "Nome *")
        self._entry(form_card, 0, 1, "phone", "Telefone")
        self._entry(form_card, 2, 0, "address", "Endereco")
        self._entry(form_card, 2, 1, "zip_code", "CEP")
        self._entry(form_card, 4, 0, "city", "Cidade")
        self._entry(form_card, 4, 1, "state", "Estado")
        self._entry(form_card, 6, 0, "email", "Email")
        self._entry(form_card, 6, 1, "description", "Descricao")

        ctk.CTkLabel(form_card, text="Status", text_color=theme.MUTED, font=theme.font(11)).grid(
            row=8, column=0, sticky="w", padx=18, pady=(0, 4)
        )
        status = ctk.CTkComboBox(
            form_card,
            values=["Ativo", "Inativo"],
            variable=self.status_var,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
            text_color=theme.TEXT,
            font=theme.font(12),
            corner_radius=theme.RADIUS_LG,
        )
        status.grid(row=9, column=0, sticky="ew", padx=18, pady=(0, 14))

        ctk.CTkLabel(form_card, text="Observacoes", text_color=theme.MUTED, font=theme.font(11)).grid(
            row=8, column=1, sticky="w", padx=18, pady=(0, 4)
        )
        self.notes = ctk.CTkTextbox(
            form_card,
            height=110,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS,
            text_color=theme.TEXT,
            font=theme.font(12),
        )
        self.notes.grid(row=9, column=1, sticky="ew", padx=18, pady=(0, 14))

        footer = ctk.CTkFrame(form_card, fg_color="transparent")
        footer.grid(row=10, column=0, columnspan=2, sticky="ew", padx=18, pady=(4, 18))
        footer.grid_columnconfigure(0, weight=1)
        ActionButton(footer, "Limpar", self._new_record).grid(row=0, column=0, sticky="w")
        ActionButton(footer, "Desativar", self._delete_selected, "danger").grid(row=0, column=1, padx=6)
        ActionButton(footer, "Salvar condominio", self._save, "primary").grid(row=0, column=2, padx=(6, 0))

    def _entry(self, master, row: int, column: int, name: str, label: str) -> None:
        ctk.CTkLabel(master, text=label, text_color=theme.MUTED, font=theme.font(11)).grid(
            row=row,
            column=column,
            sticky="w",
            padx=18,
            pady=(18 if row == 0 else 0, 4),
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
        entry.bind("<FocusIn>", lambda _event: entry.configure(border_color=theme.ACCENT))
        entry.bind("<FocusOut>", lambda _event: entry.configure(border_color=theme.BORDER))
        entry.grid(row=row + 1, column=column, sticky="ew", padx=18, pady=(0, 14))
        self.entries[name] = entry

    def _refresh(self) -> None:
        try:
            self.records = self.service.list_condominiums(active_only=False)
        except DesktopApiError as exc:
            show_error("Condominios", exc.message)
            return
        self._render_list()

    def _render_list(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        if not self.records:
            ctk.CTkLabel(
                self.list_frame,
                text="Nenhum condominio cadastrado.",
                text_color=theme.MUTED,
                font=theme.font(12),
            ).grid(row=0, column=0, sticky="w", padx=8, pady=8)
            return
        for row, record in enumerate(self.records):
            active = bool(record.get("is_active", True))
            card = ctk.CTkButton(
                self.list_frame,
                text=f"{record.get('name', '')}\n{record.get('city') or '-'} / {'Ativo' if active else 'Inativo'}",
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
        for entry in self.entries.values():
            entry.delete(0, "end")
            entry.configure(border_color=theme.BORDER, border_width=1)
        self.status_var.set("Ativo")
        if self.notes:
            self.notes.delete("1.0", "end")
        self._render_list()

    def _load_record(self, record: dict[str, Any]) -> None:
        self.selected_id = int(record["id"])
        for key, entry in self.entries.items():
            entry.delete(0, "end")
            entry.insert(0, str(record.get(key) or ""))
        self.status_var.set("Ativo" if record.get("is_active", True) else "Inativo")
        if self.notes:
            self.notes.delete("1.0", "end")
            self.notes.insert("1.0", str(record.get("notes") or ""))
        self._render_list()

    def _collect(self) -> dict[str, Any]:
        data = {key: entry.get().strip() for key, entry in self.entries.items()}
        data["notes"] = self.notes.get("1.0", "end").strip() if self.notes else ""
        data["is_active"] = self.status_var.get() == "Ativo"
        if data.get("state"):
            data["state"] = data["state"].upper()
        return data

    def _save(self) -> None:
        data = self._collect()
        if not data.get("name"):
            self.entries["name"].configure(border_color=theme.DANGER, border_width=2)
            show_error("Validacao", "Informe o nome do condominio.")
            return
        if data.get("email") and "@" not in data["email"]:
            show_error("Validacao", "Informe um email valido.")
            return
        try:
            if self.selected_id is None:
                saved = self.service.create_condominium(data)
                message = "Condominio cadastrado com sucesso."
                if self.on_created:
                    self.on_created(saved)
                if self.close_on_created:
                    self.after(100, self.destroy)
            else:
                saved = self.service.update_condominium(self.selected_id, data)
                message = "Condominio atualizado com sucesso."
        except DesktopApiError as exc:
            show_error("Condominios", exc.message)
            return
        self.selected_id = int(saved["id"])
        self._refresh()
        if self.on_changed:
            self.on_changed()
        show_info("CondoBase", message)

    def _delete_selected(self) -> None:
        if self.selected_id is None:
            show_error("Selecao", "Selecione um condominio.")
            return
        if not ask_yes_no("Desativar condominio", "Deseja desativar este condominio?"):
            return
        try:
            self.service.delete_condominium(self.selected_id)
        except DesktopApiError as exc:
            show_error("Condominios", exc.message)
            return
        self._new_record()
        self._refresh()
        if self.on_changed:
            self.on_changed()
        show_info("CondoBase", "Condominio desativado.")
