from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from app.services.setup_service import SetupService
from app.ui import theme
from app.ui.components import FloatingCard, MacWindowDots
from app.ui.dialogs import center_window
from app.ui.icons import CondoLogo
from app.utils.errors import DesktopApiError


class SetupAdminWindow(ctk.CTkToplevel):
    def __init__(self, master, setup_service: SetupService, on_created: Callable[[], None]) -> None:
        super().__init__(master)
        self.setup_service = setup_service
        self.on_created = on_created
        self.name_var = ctk.StringVar(value="Administrador CondoBase")
        self.email_var = ctk.StringVar(value="admin@condobase.local")
        self.password_var = ctk.StringVar()
        self.organization_var = ctk.StringVar(value="Organizacao principal")
        self.message_var = ctk.StringVar()

        self.title("Cadastrar primeiro administrador")
        self.configure(fg_color=theme.BG)
        center_window(self, 560, 660)
        self.transient(master)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build()

    def _build(self) -> None:
        card = FloatingCard(self, glass=True, tint=theme.PURPLE, corner_radius=theme.RADIUS_LG)
        card.grid(row=0, column=0, sticky="nsew", padx=30, pady=30)
        card.grid_columnconfigure(0, weight=1)

        MacWindowDots(card).grid(row=0, column=0, sticky="w", padx=24, pady=(20, 0))
        CondoLogo(card, size=64, canvas_bg=theme.PANEL).grid(row=1, column=0, pady=(20, 10))
        ctk.CTkLabel(card, text="Primeiro administrador", text_color=theme.TEXT, font=theme.title_font(23, "bold")).grid(
            row=2, column=0
        )
        ctk.CTkLabel(
            card,
            text="Crie o usuario inicial para liberar o acesso privado ao CondoBase.",
            text_color=theme.MUTED,
            font=theme.font(12),
            wraplength=420,
        ).grid(row=3, column=0, pady=(4, 20))

        self._entry(card, 4, "Nome", self.name_var)
        self._entry(card, 6, "E-mail", self.email_var)
        self._entry(card, 8, "Senha temporaria", self.password_var, show="*")
        self._entry(card, 10, "Organizacao", self.organization_var)

        ctk.CTkButton(
            card,
            text="Cadastrar administrador",
            command=self._create_admin,
            height=44,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color=theme.ON_ACCENT,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(13, "bold"),
        ).grid(row=12, column=0, sticky="ew", padx=34, pady=(8, 10))
        ctk.CTkButton(
            card,
            text="Cancelar",
            command=self.destroy,
            height=38,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(12, "bold"),
        ).grid(row=13, column=0, sticky="ew", padx=34, pady=(0, 12))
        ctk.CTkLabel(card, textvariable=self.message_var, text_color=theme.DANGER, font=theme.font(12)).grid(
            row=14, column=0, sticky="ew", padx=34, pady=(0, 24)
        )

    def _entry(self, master, row: int, label: str, variable: ctk.StringVar, show: str | None = None) -> None:
        ctk.CTkLabel(master, text=label, text_color=theme.MUTED, font=theme.font(11)).grid(
            row=row, column=0, sticky="w", padx=34, pady=(0, 5)
        )
        entry = ctk.CTkEntry(
            master,
            textvariable=variable,
            show=show,
            height=42,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(12),
        )
        entry.grid(row=row + 1, column=0, sticky="ew", padx=34, pady=(0, 14))

    def _create_admin(self) -> None:
        if not self.name_var.get().strip() or not self.email_var.get().strip() or not self.password_var.get():
            self.message_var.set("Informe nome, e-mail e senha.")
            return
        if len(self.password_var.get()) < 6:
            self.message_var.set("A senha deve ter pelo menos 6 caracteres.")
            return
        try:
            self.setup_service.create_admin(
                {
                    "name": self.name_var.get().strip(),
                    "email": self.email_var.get().strip(),
                    "password": self.password_var.get(),
                    "organization_name": self.organization_var.get().strip() or "Organizacao principal",
                }
            )
        except DesktopApiError as exc:
            self.message_var.set(exc.message)
            return
        self.on_created()
        self.destroy()
