from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

import customtkinter as ctk

from app.services.user_service import UserService
from app.ui import theme
from app.ui.components import FloatingCard, MacWindowDots, StatusBadge
from app.ui.dialogs import center_window, show_error
from app.ui.toasts import show_toast
from app.utils.errors import DesktopApiError

ROLE_LABELS = {
    "admin": "Administrador",
    "engenharia": "Setor obras (pode cadastrar e editar)",
    "consulta": "Funcionario (somente consulta)",
}
ROLE_VALUES_BY_LABEL = {label: role for role, label in ROLE_LABELS.items()}
ROLE_OPTIONS = (ROLE_LABELS["engenharia"], ROLE_LABELS["consulta"])


def role_label(role: str | None) -> str:
    return ROLE_LABELS.get(str(role or "consulta"), str(role or "consulta"))


def role_value(label: str) -> str:
    return ROLE_VALUES_BY_LABEL.get(label, label)


class UsersDialog(ctk.CTkToplevel):
    def __init__(self, master, service: UserService) -> None:
        super().__init__(master)
        self.service = service
        self.users: list[dict] = []
        self.selected_id: int | None = None
        self.rows_by_id: dict[int, ctk.CTkFrame] = {}

        self.title("Usuarios")
        self.configure(fg_color=theme.BG)
        center_window(self, 960, 660)
        self.minsize(860, 580)
        self.transient(master)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build()
        self.refresh()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color=theme.BG)
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 12))
        header.grid_columnconfigure(0, weight=1)
        MacWindowDots(header).grid(row=0, column=0, sticky="w", pady=(0, 14))
        ctk.CTkLabel(header, text="Usuarios", text_color=theme.TEXT, font=theme.title_font(24, "bold")).grid(
            row=1, column=0, sticky="w"
        )
        ctk.CTkLabel(
            header,
            text="Crie logins para setor obras ou funcionarios de consulta.",
            text_color=theme.MUTED,
            font=theme.font(12),
        ).grid(row=2, column=0, sticky="w")
        ctk.CTkButton(
            header,
            text="Novo usuario",
            command=self.open_create,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color=theme.ON_ACCENT,
            corner_radius=theme.RADIUS_LG,
            height=38,
            font=theme.font(12, "bold"),
        ).grid(row=1, column=1, rowspan=2, sticky="e")

        body = ctk.CTkFrame(self, fg_color=theme.BG)
        body.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 12))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        header_row = ctk.CTkFrame(
            body,
            fg_color=theme.PANEL_ALT,
            border_color=theme.SURFACE_BORDER,
            border_width=1,
            corner_radius=theme.RADIUS,
        )
        header_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self._configure_columns(header_row)
        for column, label in enumerate(("Nome", "E-mail", "Perfil", "Status", "Ultimo login", "Criado em")):
            ctk.CTkLabel(header_row, text=label, text_color=theme.MUTED, font=theme.font(10, "bold"), anchor="w").grid(
                row=0, column=column, sticky="ew", padx=10, pady=10
            )

        self.list_frame = ctk.CTkScrollableFrame(body, fg_color="transparent")
        self.list_frame.grid(row=1, column=0, sticky="nsew")
        self.list_frame.grid_columnconfigure(0, weight=1)

        footer = ctk.CTkFrame(self, fg_color=theme.BG)
        footer.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 20))
        footer.grid_columnconfigure(0, weight=1)
        self.edit_button = self._footer_button(footer, "Editar", self.open_edit)
        self.edit_button.grid(row=0, column=1, padx=6)
        self.block_button = self._footer_button(footer, "Bloquear", lambda: self.set_active(False), danger=True)
        self.block_button.grid(row=0, column=2, padx=6)
        self.activate_button = self._footer_button(footer, "Ativar", lambda: self.set_active(True))
        self.activate_button.grid(row=0, column=3, padx=6)
        self._footer_button(footer, "Fechar", self.destroy).grid(row=0, column=4, padx=(6, 0))

    def refresh(self) -> None:
        try:
            self.users = self.service.list_users()
        except DesktopApiError as exc:
            show_error("Usuarios", exc.message)
            return
        for child in self.list_frame.winfo_children():
            child.destroy()
        self.rows_by_id.clear()
        self.selected_id = None
        for index, user in enumerate(self.users):
            user_id = int(user.get("id", 0))
            row = self._row(user)
            row.grid(row=index, column=0, sticky="ew", pady=(0, 8))
            self.rows_by_id[user_id] = row
        self._update_buttons()

    def open_create(self) -> None:
        UserFormDialog(self, self.service, self.refresh)

    def open_edit(self) -> None:
        user = self._selected_user()
        if not user:
            return
        UserFormDialog(self, self.service, self.refresh, user)

    def set_active(self, value: bool) -> None:
        user = self._selected_user()
        if not user:
            return
        try:
            self.service.set_active(int(user["id"]), value)
        except DesktopApiError as exc:
            show_error("Usuarios", exc.message)
            return
        show_toast(self, "Usuarios", "Status atualizado.", "success")
        self.refresh()

    def _row(self, user: dict) -> ctk.CTkFrame:
        row = ctk.CTkFrame(
            self.list_frame,
            fg_color=theme.PANEL,
            border_color=theme.SURFACE_BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_SM,
        )
        self._configure_columns(row)
        is_active = bool(user.get("is_active"))
        values = [
            user.get("name") or "-",
            user.get("email") or "-",
            role_label(user.get("role")),
            None,
            self._date(user.get("last_login_at")),
            self._date(user.get("created_at")),
        ]
        for column, value in enumerate(values):
            if column == 3:
                badge = StatusBadge(
                    row,
                    "ATIVO" if is_active else "BLOQUEADO",
                    theme.SUCCESS if is_active else theme.DANGER,
                    theme.SUCCESS_SOFT if is_active else theme.DANGER_SOFT,
                )
                badge.grid(row=0, column=column, sticky="w", padx=10, pady=8)
                continue
            ctk.CTkLabel(row, text=value, text_color=theme.TEXT, font=theme.font(12), anchor="w").grid(
                row=0, column=column, sticky="ew", padx=10, pady=12
            )
        user_id = int(user.get("id", 0))
        self._bind_select_recursive(row, user_id)
        return row

    def _bind_select_recursive(self, widget, user_id: int) -> None:
        widget.bind("<Button-1>", lambda _event, selected=user_id: self._select(selected))
        for child in widget.winfo_children():
            self._bind_select_recursive(child, user_id)

    def _select(self, user_id: int) -> None:
        if self.selected_id in self.rows_by_id:
            self.rows_by_id[self.selected_id].configure(fg_color=theme.PANEL, border_color=theme.SURFACE_BORDER)
        self.selected_id = user_id
        self.rows_by_id[user_id].configure(fg_color=theme.ACCENT_SOFT, border_color=theme.ACCENT)
        self._update_buttons()

    def _selected_user(self) -> dict | None:
        if self.selected_id is None:
            show_error("Usuarios", "Selecione um usuario.")
            return None
        return next((user for user in self.users if int(user.get("id", 0)) == self.selected_id), None)

    def _update_buttons(self) -> None:
        state = "normal" if self.selected_id is not None else "disabled"
        self.edit_button.configure(state=state)
        self.block_button.configure(state=state)
        self.activate_button.configure(state=state)

    @staticmethod
    def _configure_columns(frame: ctk.CTkFrame) -> None:
        for column, weight in enumerate((2, 3, 1, 1, 2, 2)):
            frame.grid_columnconfigure(column, weight=weight, uniform="users")

    @staticmethod
    def _date(value: str | None) -> str:
        if not value:
            return "-"
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%d/%m/%Y %H:%M")
        except ValueError:
            return value

    @staticmethod
    def _footer_button(master, text: str, command: Callable[[], None], danger: bool = False) -> ctk.CTkButton:
        return ctk.CTkButton(
            master,
            text=text,
            command=command,
            height=38,
            fg_color="#FFF0EF" if danger else theme.INPUT,
            hover_color="#FFE4E2" if danger else theme.PANEL_SOFT,
            text_color=theme.DANGER if danger else theme.TEXT,
            border_color="#FFD0CC" if danger else theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(12, "bold"),
        )


class UserFormDialog(ctk.CTkToplevel):
    def __init__(self, master, service: UserService, on_saved: Callable[[], None], user: dict | None = None) -> None:
        super().__init__(master)
        self.service = service
        self.on_saved = on_saved
        self.user = user
        self.name_var = ctk.StringVar(value=str(user.get("name", "")) if user else "")
        self.email_var = ctk.StringVar(value=str(user.get("email", "")) if user else "")
        self.role_var = ctk.StringVar(value=role_label(str(user.get("role", "engenharia")) if user else "engenharia"))
        self.password_var = ctk.StringVar()
        self.message_var = ctk.StringVar()

        self.title("Editar usuario" if user else "Novo usuario")
        self.configure(fg_color=theme.BG)
        center_window(self, 520, 520)
        self.transient(master)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build()

    def _build(self) -> None:
        card = FloatingCard(self, glass=True, tint=theme.ACCENT, corner_radius=theme.RADIUS_LG)
        card.grid(row=0, column=0, sticky="nsew", padx=26, pady=26)
        card.grid_columnconfigure(0, weight=1)
        MacWindowDots(card).grid(row=0, column=0, sticky="w", padx=24, pady=(20, 0))
        ctk.CTkLabel(card, text="Usuario", text_color=theme.TEXT, font=theme.title_font(22, "bold")).grid(
            row=1, column=0, sticky="w", padx=24, pady=(18, 16)
        )
        self._entry(card, 2, "Nome", self.name_var)
        self._entry(card, 4, "E-mail", self.email_var)
        self._entry(card, 6, "Senha temporaria" if not self.user else "Nova senha (opcional)", self.password_var, show="*")
        ctk.CTkLabel(card, text="Perfil", text_color=theme.MUTED, font=theme.font(11)).grid(row=8, column=0, sticky="w", padx=24, pady=(0, 5))
        role = ctk.CTkComboBox(card, values=list(ROLE_OPTIONS), variable=self.role_var, fg_color=theme.INPUT, border_color=theme.BORDER, button_color=theme.ACCENT, text_color=theme.TEXT, corner_radius=theme.RADIUS_LG)
        role.grid(row=9, column=0, sticky="ew", padx=24, pady=(0, 16))
        ctk.CTkButton(card, text="Salvar", command=self._save, fg_color=theme.ACCENT, hover_color=theme.ACCENT_HOVER, text_color=theme.ON_ACCENT, corner_radius=theme.RADIUS_LG, height=40).grid(row=10, column=0, sticky="ew", padx=24, pady=(4, 10))
        ctk.CTkButton(card, text="Cancelar", command=self.destroy, fg_color=theme.INPUT, hover_color=theme.PANEL_SOFT, text_color=theme.TEXT, border_color=theme.BORDER, border_width=1, corner_radius=theme.RADIUS_LG, height=38).grid(row=11, column=0, sticky="ew", padx=24)
        ctk.CTkLabel(card, textvariable=self.message_var, text_color=theme.DANGER, font=theme.font(12)).grid(row=12, column=0, sticky="ew", padx=24, pady=(12, 22))

    def _entry(self, master, row: int, label: str, variable: ctk.StringVar, show: str | None = None) -> None:
        ctk.CTkLabel(master, text=label, text_color=theme.MUTED, font=theme.font(11)).grid(row=row, column=0, sticky="w", padx=24, pady=(0, 5))
        ctk.CTkEntry(master, textvariable=variable, show=show, fg_color=theme.INPUT, border_color=theme.BORDER, text_color=theme.TEXT, corner_radius=theme.RADIUS_LG, height=40).grid(row=row + 1, column=0, sticky="ew", padx=24, pady=(0, 14))

    def _save(self) -> None:
        if not self.name_var.get().strip() or not self.email_var.get().strip():
            self.message_var.set("Informe nome e e-mail.")
            return
        data = {
            "name": self.name_var.get().strip(),
            "email": self.email_var.get().strip(),
            "role": role_value(self.role_var.get()),
            "is_active": True,
        }
        if self.password_var.get():
            data["password"] = self.password_var.get()
        elif not self.user:
            self.message_var.set("Informe uma senha temporaria.")
            return
        try:
            if self.user:
                self.service.update_user(int(self.user["id"]), data)
            else:
                self.service.create_user(data)
        except DesktopApiError as exc:
            self.message_var.set(exc.message)
            return
        self.on_saved()
        self.destroy()
