from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import customtkinter as ctk

from app.config import STATUS_OPTIONS
from app.models import Unit
from app.services.unit_service import UnitService
from app.ui import theme
from app.ui.components import MacWindowDots
from app.ui.condominiums_view import CondominiumsDialog
from app.ui.dialogs import center_window, show_error, show_info
from app.utils.errors import DesktopApiError

logger = logging.getLogger(__name__)


class UnitFormDialog(ctk.CTkToplevel):
    REQUIRED_FIELDS = {"condominium", "block_letter", "lot_number"}

    def __init__(
        self,
        master,
        service: UnitService,
        on_saved: Callable[[], None],
        unit: Unit | None = None,
    ) -> None:
        super().__init__(master)
        self.service = service
        self.on_saved = on_saved
        self.unit = unit
        self.entries: dict[str, ctk.CTkEntry | ctk.CTkComboBox] = {}
        self.condominiums_by_name: dict[str, int] = {}
        self.condominium_combo: ctk.CTkComboBox | None = None
        self.notes_box: ctk.CTkTextbox | None = None

        self.title("Editar unidade" if unit else "Nova unidade")
        self.configure(fg_color=theme.BG)
        center_window(self, 780, 780)
        self.minsize(700, 680)
        self.transient(master)
        self.grab_set()

        if not self._load_condominiums():
            self.after(100, self.destroy)
            return
        if not self.condominiums_by_name and not self._ensure_condominium_available():
            self.after(100, self.destroy)
            return

        self._build()
        if unit:
            self._load_unit(unit)

    def _load_condominiums(self) -> bool:
        try:
            records = self.service.list_condominium_records()
        except DesktopApiError as exc:
            show_error("Condomínios", exc.message)
            return False
        self.condominiums_by_name = {record["name"]: int(record["id"]) for record in records}
        return True

    def _ensure_condominium_available(self) -> bool:
        """Offer to create a condominium inline when none exist yet, instead of dead-ending."""
        CondominiumsDialog(
            self,
            self.service.condominium_service,
            on_created=self._condominium_created,
            start_new=True,
            close_on_created=True,
        ).wait_window()
        return bool(self.condominiums_by_name)

    def _condominium_created(self, record: dict) -> None:
        self._load_condominiums()
        if self.condominium_combo is not None:
            self.condominium_combo.configure(values=list(self.condominiums_by_name))
            name = record.get("name")
            if name:
                self.condominium_combo.set(name)

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color=theme.BG)
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 10))
        header.grid_columnconfigure(0, weight=1)

        MacWindowDots(header).grid(row=0, column=0, sticky="w", pady=(0, 14))

        title = "Editar unidade" if self.unit else "Nova unidade"
        ctk.CTkLabel(
            header,
            text=title,
            font=theme.title_font(24, "bold"),
            text_color=theme.TEXT,
        ).grid(row=1, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Preencha os dados cadastrais, endereco e responsaveis vinculados.",
            font=theme.font(12),
            text_color=theme.MUTED,
        ).grid(row=2, column=0, sticky="w", pady=(2, 0))

        scroll = ctk.CTkScrollableFrame(self, fg_color=theme.BG)
        scroll.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 12))
        scroll.grid_columnconfigure(0, weight=1)

        self._identification_section(scroll).grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self._address_section(scroll).grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self._people_section(scroll).grid(row=2, column=0, sticky="ew", pady=(0, 10))
        self._contact_section(scroll).grid(row=3, column=0, sticky="ew", pady=(0, 10))
        self._control_section(scroll).grid(row=4, column=0, sticky="ew", pady=(0, 10))

        footer = ctk.CTkFrame(self, fg_color=theme.BG)
        footer.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 20))
        footer.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            footer,
            text="Limpar campos",
            command=self._clear_fields,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            font=theme.font(12, "bold"),
            height=42,
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            footer,
            text="Cancelar",
            command=self.destroy,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            font=theme.font(12, "bold"),
            height=42,
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=1, padx=8)
        ctk.CTkButton(
            footer,
            text="Salvar unidade",
            command=self._save,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color=theme.ON_ACCENT,
            font=theme.font(12, "bold"),
            height=42,
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=2)

    def _identification_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Identificacao")
        self._condominium_field(frame, 1, 0)
        self._entry(frame, 1, 1, "block_letter", "Quadra *")
        self._entry(frame, 3, 0, "lot_number", "Lote *")
        return frame

    def _condominium_field(self, master, row: int, column: int) -> None:
        self._field_label(master, row, column, "Condomínio *")
        names = list(self.condominiums_by_name)

        wrapper = ctk.CTkFrame(master, fg_color="transparent")
        wrapper.grid(row=row + 1, column=column, sticky="ew", padx=(14, 8), pady=(0, 14))
        wrapper.grid_columnconfigure(0, weight=1)

        combo = ctk.CTkComboBox(
            wrapper,
            values=names,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
            text_color=theme.TEXT,
            dropdown_fg_color=theme.PANEL,
            dropdown_hover_color=theme.PANEL_SOFT,
            dropdown_text_color=theme.TEXT,
            font=theme.font(12),
            corner_radius=theme.RADIUS_LG,
        )
        combo.set(names[0])
        combo.grid(row=0, column=0, sticky="ew")
        self.condominium_combo = combo

        ctk.CTkButton(
            wrapper,
            text="+ Novo",
            command=self._open_new_condominium,
            width=64,
            height=28,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.ACCENT,
            border_color=theme.BORDER,
            border_width=1,
            font=theme.font(11, "bold"),
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=1, padx=(6, 0))

    def _open_new_condominium(self) -> None:
        CondominiumsDialog(
            self,
            self.service.condominium_service,
            on_created=self._condominium_created,
            start_new=True,
            close_on_created=True,
        )

    def _address_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Endereco")
        self._entry(frame, 1, 0, "street_name", "Rua")
        self._entry(frame, 1, 1, "house_number", "Numero da casa")
        return frame

    def _people_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Pessoas vinculadas")
        self._entry(frame, 1, 0, "resident_name", "Morador")
        self._entry(frame, 1, 1, "owner_name", "Proprietario")
        self._entry(frame, 3, 0, "landlord_name", "Locador")
        return frame

    def _contact_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Contato")
        self._entry(frame, 1, 0, "phone", "Telefone")
        self._entry(frame, 1, 1, "email", "E-mail")
        return frame

    def _control_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Controle")
        self._field_label(frame, 1, 0, "Status")
        status = ctk.CTkComboBox(
            frame,
            values=list(STATUS_OPTIONS),
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
            text_color=theme.TEXT,
            dropdown_fg_color=theme.PANEL,
            dropdown_hover_color=theme.PANEL_SOFT,
            dropdown_text_color=theme.TEXT,
            font=theme.font(12),
            corner_radius=theme.RADIUS_LG,
        )
        status.set("ativo")
        status.grid(row=2, column=0, sticky="ew", padx=(14, 8), pady=(0, 14))
        self.entries["status"] = status

        self._field_label(frame, 1, 1, "Observacoes")
        self.notes_box = ctk.CTkTextbox(
            frame,
            height=112,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            text_color=theme.TEXT,
            font=theme.font(12),
            corner_radius=theme.RADIUS,
        )
        self.notes_box.bind("<FocusIn>", lambda _event: self.notes_box.configure(border_color=theme.ACCENT))
        self.notes_box.bind("<FocusOut>", lambda _event: self.notes_box.configure(border_color=theme.BORDER))
        self.notes_box.grid(row=2, column=1, sticky="ew", padx=(8, 14), pady=(0, 14))
        return frame

    def _section(self, master, title: str) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(
            master,
            fg_color=theme.PANEL,
            border_color=theme.SURFACE_BORDER,
            border_width=1,
            corner_radius=theme.RADIUS,
        )
        frame.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(
            frame,
            text=theme.track(title),
            font=theme.data_font(10, "bold"),
            text_color=theme.MUTED,
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 8))
        ctk.CTkFrame(frame, fg_color=theme.BORDER, height=1).grid(
            row=0, column=1, sticky="ew", padx=(10, 14), pady=(12, 8)
        )
        return frame

    def _entry(self, master, row: int, column: int, name: str, label: str) -> None:
        self._field_label(master, row, column, label)
        entry = ctk.CTkEntry(
            master,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            text_color=theme.TEXT,
            font=theme.font(12),
            corner_radius=theme.RADIUS_LG,
        )
        entry.bind("<FocusIn>", lambda _event: entry.configure(border_color=theme.ACCENT))
        entry.bind("<FocusOut>", lambda _event: entry.configure(border_color=theme.BORDER))
        entry.grid(
            row=row + 1,
            column=column,
            sticky="ew",
            padx=(14, 8) if column == 0 else (8, 14),
            pady=(0, 14),
        )
        self.entries[name] = entry

    def _field_label(self, master, row: int, column: int, label: str) -> None:
        ctk.CTkLabel(master, text=label, text_color=theme.MUTED, font=theme.font(11)).grid(
            row=row,
            column=column,
            sticky="w",
            padx=(14, 8) if column == 0 else (8, 14),
            pady=(0, 4),
        )

    def _load_unit(self, unit: Unit) -> None:
        data = unit.as_dict()
        if self.condominium_combo and unit.condominium:
            self.condominium_combo.set(unit.condominium)
        for name, widget in self.entries.items():
            value = str(data.get(name, "") or "")
            if isinstance(widget, ctk.CTkComboBox):
                widget.set(value or "ativo")
            else:
                widget.insert(0, value)
        if self.notes_box:
            self.notes_box.insert("1.0", unit.notes)

    def _collect_data(self) -> dict[str, Any]:
        data: dict[str, Any] = {}
        selected_condominium = self.condominium_combo.get().strip() if self.condominium_combo else ""
        data["condominium"] = selected_condominium
        data["condominium_id"] = self.condominiums_by_name.get(selected_condominium)
        for name, widget in self.entries.items():
            data[name] = widget.get().strip()
        if self.notes_box:
            data["notes"] = self.notes_box.get("1.0", "end").strip()
        return data

    def _save(self) -> None:
        data = self._collect_data()
        self._mark_required_fields(data)
        validation_errors = self._validate(data)
        if validation_errors:
            show_error("Validação", "\n".join(validation_errors))
            return

        try:
            if self.unit and self.unit.id is not None:
                self.service.update_unit(self.unit.id, data)
                message = "Alteracoes salvas com sucesso."
            else:
                self.service.create_unit(data)
                message = "Unidade cadastrada com sucesso."
        except DesktopApiError as exc:
            show_error("CondoBase", exc.message)
            return
        except Exception as exc:
            logger.exception("Erro ao salvar unidade")
            show_error("Erro", f"Nao foi possivel salvar a unidade.\n{exc}")
            return

        show_info("CondoBase", message)
        self.on_saved()
        self.destroy()

    def _mark_required_fields(self, data: dict[str, Any]) -> None:
        for field in self.REQUIRED_FIELDS:
            widget = self.condominium_combo if field == "condominium" else self.entries.get(field)
            if isinstance(widget, ctk.CTkEntry):
                widget.configure(
                    border_color=theme.DANGER if not data.get(field) else theme.BORDER,
                    border_width=2 if not data.get(field) else 1,
                )
            elif isinstance(widget, ctk.CTkComboBox):
                widget.configure(border_color=theme.DANGER if not data.get(field) else theme.BORDER)

    @staticmethod
    def _validate(data: dict[str, Any]) -> list[str]:
        errors: list[str] = []
        if not data.get("condominium_id"):
            errors.append("Selecione um condomínio.")
        if not data.get("block_letter"):
            errors.append("Informe a quadra.")
        if not data.get("lot_number"):
            errors.append("Informe o lote.")
        email = data.get("email")
        if email and "@" not in str(email):
            errors.append("Informe um e-mail válido.")
        return errors

    def _clear_fields(self) -> None:
        if self.condominium_combo and self.condominiums_by_name:
            self.condominium_combo.set(next(iter(self.condominiums_by_name)))
        for name, widget in self.entries.items():
            if isinstance(widget, ctk.CTkComboBox):
                widget.set("ativo")
            else:
                widget.delete(0, "end")
                widget.configure(border_color=theme.BORDER, border_width=1)
        if self.notes_box:
            self.notes_box.delete("1.0", "end")
