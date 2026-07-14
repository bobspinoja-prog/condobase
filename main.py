from __future__ import annotations

import logging
import tkinter as tk
from tkinter import messagebox

from app.api_client import ApiClient
from app.config import ensure_directories
from app.logging_config import setup_logging
from app.services.auth_service import AuthService
from app.session import SessionManager
from app.ui.login_window import LoginWindow
from app.ui.main_window import CondoBaseApp


def main() -> None:
    ensure_directories()
    setup_logging()
    logging.info("Inicializando CondoBase")

    api: ApiClient | None = None
    try:
        session = SessionManager()
        api = ApiClient(session)
        auth_service = AuthService(api, session)

        while True:
            login = LoginWindow(session, api, auth_service)
            login.mainloop()
            if not login.authenticated:
                break

            app = CondoBaseApp(session=session, api=api, auth_service=auth_service)
            app.mainloop()
            if not getattr(app, "logged_out", False):
                break
    except Exception:
        logging.exception("Erro fatal na inicializacao do aplicativo")
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "CondoBase",
            "Nao foi possivel iniciar o CondoBase. Consulte logs/condobase_desktop.log.",
        )
        root.destroy()
        raise
    finally:
        if api is not None:
            try:
                api.close()
            except Exception:
                pass


if __name__ == "__main__":
    main()
