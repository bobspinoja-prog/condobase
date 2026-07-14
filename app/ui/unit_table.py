from __future__ import annotations

from collections.abc import Callable
from tkinter import Menu

import customtkinter as ctk

from app.models import Unit
from app.ui import theme
from app.ui.components import StatusBadge


class UnitTable(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master, fg_color="transparent")
        self.units_by_id: dict[int, Unit] = {}
        self.rows_by_id: dict[int, ctk.CTkFrame] = {}
        self.selected_id: int | None = None
        self._selection_callback: Callable[[], None] | None = None
        self._double_click_callback: Callable[[], None] | None = None
        self._context_callbacks: dict[str, Callable[[], None]] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.header = ctk.CTkFrame(
            self,
            fg_color=theme.PANEL_ALT,
            border_color=theme.SURFACE_BORDER,
            border_width=1,
            corner_radius=theme.RADIUS,
        )
        self.header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self._configure_columns(self.header)
        headers = ["Condominio", "Quadra", "Lote", "Rua", "No.", "Morador", "Proprietario", "Locador", "Status"]
        for column, label in enumerate(headers):
            ctk.CTkLabel(
                self.header,
                text=theme.track(label) if column in (1, 2, 4) else label,
                text_color=theme.MUTED,
                font=theme.data_font(10) if column in (1, 2, 4) else theme.font(10, "bold"),
                anchor="w",
            ).grid(row=0, column=column, sticky="ew", padx=10, pady=10)

        self.body = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=theme.INPUT,
            scrollbar_button_hover_color=theme.PANEL_SOFT,
        )
        self.body.grid(row=1, column=0, sticky="nsew")
        self.body.grid_columnconfigure(0, weight=1)

    def set_units(self, units: list[Unit]) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        self.units_by_id.clear()
        self.rows_by_id.clear()
        self.selected_id = None

        for row_index, unit in enumerate(units):
            if unit.id is None:
                continue
            self.units_by_id[unit.id] = unit
            row = self._build_row(self.body, unit)
            row.grid(row=row_index, column=0, sticky="ew", pady=(0, 8))
            self.rows_by_id[unit.id] = row
        self._notify_selection()

    def selected_unit(self) -> Unit | None:
        if self.selected_id is None:
            return None
        return self.units_by_id.get(self.selected_id)

    def bind_double_click(self, callback: Callable[[], None]) -> None:
        self._double_click_callback = callback

    def bind_selection(self, callback: Callable[[], None]) -> None:
        self._selection_callback = callback

    def bind_context_menu(
        self,
        visualize: Callable[[], None],
        edit: Callable[[], None] | None,
        deactivate: Callable[[], None] | None,
    ) -> None:
        self._context_callbacks = {"Visualizar": visualize}
        if edit:
            self._context_callbacks["Editar"] = edit
        if deactivate:
            self._context_callbacks["Desativar"] = deactivate

    def _build_row(self, master, unit: Unit) -> ctk.CTkFrame:
        row = ctk.CTkFrame(
            master,
            fg_color=theme.PANEL,
            border_color=theme.SURFACE_BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_SM,
            height=theme.ROW_HEIGHT,
        )
        row.grid_propagate(False)
        self._configure_columns(row)

        values = [
            unit.condominium,
            unit.block_letter,
            unit.lot_number,
            unit.street_name,
            unit.house_number,
            unit.resident_name,
            unit.owner_name,
            unit.landlord_name,
        ]
        for column, value in enumerate(values):
            is_data = column in (1, 2, 4)
            ctk.CTkLabel(
                row,
                text=value or "-",
                text_color=theme.TEXT if value else theme.SUBTLE,
                font=theme.data_font(12, "bold") if is_data else theme.font(12),
                anchor="w",
            ).grid(row=0, column=column, sticky="ew", padx=10, pady=10)

        StatusBadge.for_unit_status(row, unit.status).grid(row=0, column=8, sticky="w", padx=10, pady=14)

        self._bind_row_events(row, unit.id or 0)
        return row

    def _bind_row_events(self, widget, unit_id: int) -> None:
        widget.bind("<Enter>", lambda _event: self._set_row_hover(unit_id, True))
        widget.bind("<Leave>", lambda _event: self._set_row_hover(unit_id, False))
        widget.bind("<Button-1>", lambda _event: self._select(unit_id))
        widget.bind("<Double-Button-1>", lambda _event: self._double_click(unit_id))
        widget.bind("<Button-3>", lambda event: self._show_context_menu(event, unit_id))
        for child in widget.winfo_children():
            self._bind_row_events(child, unit_id)

    def _select(self, unit_id: int) -> None:
        if self.selected_id in self.rows_by_id:
            self._style_row(self.selected_id, selected=False)
        self.selected_id = unit_id
        self._style_row(unit_id, selected=True)
        self._notify_selection()

    def _double_click(self, unit_id: int) -> None:
        self._select(unit_id)
        if self._double_click_callback:
            self._double_click_callback()

    def _show_context_menu(self, event, unit_id: int) -> None:
        self._select(unit_id)
        if not self._context_callbacks:
            return
        menu = Menu(self, tearoff=0, bg=theme.PANEL, fg=theme.TEXT, activebackground=theme.PURPLE)
        menu.configure(activeforeground=theme.ON_ACCENT)
        for label, callback in self._context_callbacks.items():
            menu.add_command(label=label, command=callback)
        menu.tk_popup(event.x_root, event.y_root)

    def _set_row_hover(self, unit_id: int, active: bool) -> None:
        if self.selected_id == unit_id:
            return
        row = self.rows_by_id.get(unit_id)
        if row:
            row.configure(fg_color=theme.PANEL_SOFT if active else theme.PANEL)

    def _style_row(self, unit_id: int, selected: bool) -> None:
        row = self.rows_by_id.get(unit_id)
        if not row:
            return
        row.configure(
            fg_color=theme.ACCENT_SOFT if selected else theme.PANEL,
            border_color=theme.ACCENT if selected else theme.SURFACE_BORDER,
        )

    def _notify_selection(self) -> None:
        if self._selection_callback:
            self._selection_callback()

    @staticmethod
    def _configure_columns(frame: ctk.CTkFrame) -> None:
        weights = [3, 1, 1, 3, 1, 2, 2, 2, 2]
        for column, weight in enumerate(weights):
            frame.grid_columnconfigure(column, weight=weight, uniform="unit_table")
