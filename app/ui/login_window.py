from __future__ import annotations

import logging
from collections.abc import Callable

import customtkinter as ctk

from app.api_client import ApiClient
from app.config import APP_NAME, DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD, DEFAULT_API_BASE_URL, resource_path
from app.local_api import LocalApiManager
from app.services.auth_service import AuthService
from app.services.setup_service import SetupService
from app.session import SessionManager
from app.ui import theme
from app.ui.components import FloatingCard, MacWindowDots
from app.ui.dialogs import center_window
from app.ui.icons import CondoLogo
from app.ui.setup_admin_window import SetupAdminWindow
from app.utils.errors import ApiConnectionError, ApiTimeoutError, ApiUnauthorizedError, DesktopApiError

logger = logging.getLogger(__name__)


class LoginWindow(ctk.CTk):
    def __init__(self, session: SessionManager, api: ApiClient, auth_service: AuthService) -> None:
        super().__init__()
        theme.setup_theme()
        self.session = session
        self.api = api
        self.auth_service = auth_service
        self.setup_service = SetupService(api)
        self.local_api = LocalApiManager(session)
        self.authenticated = False
        self.setup_admin_available = False

        self.title(f"{APP_NAME} - Login")
        icon_path = resource_path("assets", "app_icon.ico")
        if icon_path.exists():
            self.iconbitmap(icon_path)
        self.geometry("520x670")
        self.minsize(480, 620)
        self.configure(fg_color=theme.BG)
        center_window(self, 520, 670)

        self.email_var = ctk.StringVar(value=self.session.user.email if self.session.user else DEFAULT_ADMIN_EMAIL)
        self.password_var = ctk.StringVar(value="")
        self.remember_var = ctk.BooleanVar(value=True)
        self.api_url_var = ctk.StringVar(value=self.session.api_base_url)
        self.message_var = ctk.StringVar(value="")
        self.server_status_var = ctk.StringVar(value=f"Host: {self.session.api_base_url}")

        self._build()
        self.after(150, self._ensure_local_host_on_start)
        if self.session.load_saved_session():
            self.after(250, self._try_saved_session)

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        card = FloatingCard(self, glass=True, tint=theme.ACCENT, corner_radius=theme.RADIUS_LG)
        card.grid(row=0, column=0, sticky="nsew", padx=34, pady=34)
        card.grid_columnconfigure(0, weight=1)

        MacWindowDots(card).grid(row=0, column=0, sticky="w", padx=24, pady=(20, 0))
        CondoLogo(card, size=74, canvas_bg=theme.PANEL).grid(row=1, column=0, pady=(20, 16))
        ctk.CTkLabel(card, text="CondoBase", font=theme.title_font(28, "bold"), text_color=theme.TEXT).grid(
            row=2, column=0
        )
        ctk.CTkLabel(
            card,
            text="Cliente desktop conectado à API central",
            font=theme.font(12),
            text_color=theme.MUTED,
        ).grid(row=3, column=0, pady=(4, 12))

        ctk.CTkLabel(
            card,
            text=f"Login inicial: {DEFAULT_ADMIN_EMAIL} / senha {DEFAULT_ADMIN_PASSWORD}",
            font=theme.font(11),
            text_color=theme.MUTED,
        ).grid(row=4, column=0, sticky="ew", padx=34, pady=(0, 12))

        self._entry(card, 5, "E-mail", self.email_var)
        self._entry(card, 7, "Senha", self.password_var, show="*")

        ctk.CTkCheckBox(
            card,
            text="Lembrar sessão",
            variable=self.remember_var,
            text_color=theme.MUTED,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            border_color=theme.BORDER,
            font=theme.font(12),
        ).grid(row=9, column=0, sticky="w", padx=34, pady=(4, 12))

        ctk.CTkButton(
            card,
            text="Entrar",
            command=self._login,
            height=44,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color=theme.ON_ACCENT,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(13, "bold"),
        ).grid(row=10, column=0, sticky="ew", padx=34, pady=(2, 10))

        ctk.CTkButton(
            card,
            text="Configurar servidor",
            command=self._open_server_config,
            height=38,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(12, "bold"),
        ).grid(row=11, column=0, sticky="ew", padx=34, pady=(0, 12))

        self.setup_button = ctk.CTkButton(
            card,
            text="Cadastrar Administrador",
            command=self._open_setup_admin,
            height=38,
            fg_color=theme.PURPLE,
            hover_color=theme.PURPLE_HOVER,
            text_color=theme.ON_ACCENT,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(12, "bold"),
        )
        self.setup_button.grid(row=12, column=0, sticky="ew", padx=34, pady=(0, 12))
        self.setup_button.grid_remove()

        retry_row = ctk.CTkFrame(card, fg_color="transparent")
        retry_row.grid(row=13, column=0, sticky="ew", padx=34, pady=(0, 12))
        retry_row.grid_columnconfigure((0, 1, 2), weight=1)
        ctk.CTkButton(
            retry_row,
            text="Iniciar host local",
            command=self._start_local_host,
            height=34,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(11, "bold"),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(
            retry_row,
            text="Tentar novamente",
            command=self._login,
            height=34,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(11, "bold"),
        ).grid(row=0, column=1, sticky="ew", padx=6)
        ctk.CTkButton(
            retry_row,
            text="Sair",
            command=self.destroy,
            height=34,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(11, "bold"),
        ).grid(row=0, column=2, sticky="ew", padx=(6, 0))

        ctk.CTkLabel(card, textvariable=self.message_var, text_color=theme.DANGER, font=theme.font(12)).grid(
            row=14, column=0, sticky="ew", padx=34, pady=(0, 20)
        )

        ctk.CTkLabel(
            card,
            textvariable=self.server_status_var,
            text_color=theme.SUBTLE,
            font=theme.data_font(10),
        ).grid(row=15, column=0, pady=(0, 28))

    def _ensure_local_host_on_start(self) -> None:
        if self.local_api.can_manage():
            self._start_local_host(silent=True)
            return
        self._load_setup_status()

    def _start_local_host(self, silent: bool = False) -> bool:
        if not silent:
            self.message_var.set("Iniciando host local...")
        self.update_idletasks()
        if not self.local_api.can_manage():
            self.session.set_api_base_url(DEFAULT_API_BASE_URL)
            self.api_url_var.set(DEFAULT_API_BASE_URL)
            self.server_status_var.set(f"Host: {self.session.api_base_url}")
            self.local_api = LocalApiManager(self.session)
        ok, message = self.local_api.ensure_running()
        self.server_status_var.set(message)
        self.message_var.set("Host local pronto para login." if ok else message)
        if ok:
            self._load_setup_status()
        return ok

    def _load_setup_status(self) -> None:
        try:
            status = self.setup_service.status()
        except (ApiConnectionError, ApiTimeoutError) as exc:
            self.message_var.set(exc.message)
            return
        except DesktopApiError:
            return
        self.setup_admin_available = not bool(status.get("admin_exists"))
        if self.setup_admin_available:
            self.setup_button.grid()
            self.message_var.set("Nenhum administrador encontrado. Cadastre o primeiro acesso.")
        else:
            self.setup_button.grid_remove()

    def _entry(self, master, row: int, label: str, variable: ctk.StringVar, show: str | None = None) -> None:
        ctk.CTkLabel(master, text=label, text_color=theme.MUTED, font=theme.font(11)).grid(
            row=row, column=0, sticky="w", padx=34, pady=(0, 5)
        )
        entry = ctk.CTkEntry(
            master,
            textvariable=variable,
            show=show,
            height=44,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(13),
        )
        entry.grid(row=row + 1, column=0, sticky="ew", padx=34, pady=(0, 14))
        entry.bind("<Return>", lambda _event: self._login())
        entry.bind("<FocusIn>", lambda _event: entry.configure(border_color=theme.ACCENT))
        entry.bind("<FocusOut>", lambda _event: entry.configure(border_color=theme.BORDER))

    def _try_saved_session(self) -> None:
        self.message_var.set("Validando sessão salva...")
        try:
            self.auth_service.me()
        except ApiUnauthorizedError:
            self.session.clear()
            self.message_var.set("Sessão expirada. Faça login novamente.")
            return
        except (ApiConnectionError, ApiTimeoutError) as exc:
            self.message_var.set(exc.message)
            return
        except DesktopApiError as exc:
            self.message_var.set(exc.message)
            return
        self._finish_login()

    def _login(self) -> None:
        email = self.email_var.get().strip()
        password = self.password_var.get()
        if not email or not password:
            self.message_var.set("Informe e-mail e senha.")
            return

        self.message_var.set("Entrando...")
        self.update_idletasks()
        if self.local_api.can_manage() and not self.local_api.health():
            if not self._start_local_host(silent=True):
                return
            self.message_var.set("Entrando...")
            self.update_idletasks()
        try:
            self.auth_service.login(email, password, self.remember_var.get())
        except ApiUnauthorizedError:
            self.message_var.set("E-mail ou senha inválidos.")
            return
        except (ApiConnectionError, ApiTimeoutError) as exc:
            logger.warning("Servidor CondoBase indisponivel no login")
            self.message_var.set(exc.message)
            self._load_setup_status()
            return
        except DesktopApiError as exc:
            self.message_var.set(exc.message)
            return
        self._finish_login()

    def _finish_login(self) -> None:
        self.authenticated = True
        self.destroy()

    def _open_server_config(self) -> None:
        ServerConfigDialog(self, self.session, self.api_url_var, self._on_server_saved)

    def _on_server_saved(self, url: str) -> None:
        self.session.set_api_base_url(url)
        self.server_status_var.set(f"Host: {self.session.api_base_url}")
        self.message_var.set("Servidor atualizado. Tente entrar novamente.")
        self.after(100, self._ensure_local_host_on_start)

    def _open_setup_admin(self) -> None:
        SetupAdminWindow(self, self.setup_service, self._on_admin_created)

    def _on_admin_created(self) -> None:
        self.setup_admin_available = False
        self.setup_button.grid_remove()
        self.message_var.set("Administrador criado. Entre com o e-mail e senha cadastrados.")


class ServerConfigDialog(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        session: SessionManager,
        api_url_var: ctk.StringVar,
        on_saved: Callable[[str], None],
    ) -> None:
        super().__init__(master)
        self.session = session
        self.api_url_var = api_url_var
        self.on_saved = on_saved

        self.title("Configurar servidor")
        self.configure(fg_color=theme.BG)
        center_window(self, 520, 240)
        self.transient(master)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        card = FloatingCard(self, glass=True, tint=theme.ACCENT, corner_radius=theme.RADIUS_LG)
        card.grid(row=0, column=0, sticky="nsew", padx=18, pady=18)
        card.grid_columnconfigure(0, weight=1)

        MacWindowDots(card).grid(row=0, column=0, sticky="w", padx=24, pady=(20, 0))

        ctk.CTkLabel(
            card,
            text="Endereço da API CondoBase",
            text_color=theme.TEXT,
            font=theme.title_font(18, "bold"),
        ).grid(row=1, column=0, sticky="w", padx=24, pady=(14, 8))
        entry = ctk.CTkEntry(
            card,
            textvariable=api_url_var,
            height=42,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(12),
        )
        entry.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 18))

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 20))
        buttons.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(
            buttons,
            text="Cancelar",
            command=self.destroy,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=1, padx=(0, 8))
        ctk.CTkButton(
            buttons,
            text="Salvar",
            command=self._save,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color=theme.ON_ACCENT,
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=2)

    def _save(self) -> None:
        self.on_saved(self.api_url_var.get())
        self.destroy()
