from __future__ import annotations

import customtkinter as ctk

from app.ui import theme
from app.ui.components import FloatingCard, MacWindowDots


def center_window(window, width: int, height: int) -> None:
    window.update_idletasks()
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    x = int((screen_width - width) / 2)
    y = int((screen_height - height) / 2)
    window.geometry(f"{width}x{height}+{x}+{y}")


class _MessageDialog(ctk.CTkToplevel):
    _ACCENTS = {"error": theme.DANGER, "info": theme.ACCENT, "question": theme.PURPLE}

    def __init__(self, title: str, message: str, kind: str, confirm: bool = False) -> None:
        super().__init__()
        self.result = False
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color=theme.BG)
        self.grid_columnconfigure(0, weight=1)

        accent = self._ACCENTS.get(kind, theme.ACCENT)
        card = FloatingCard(self, glass=True, tint=accent, corner_radius=theme.RADIUS_LG)
        card.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        card.grid_columnconfigure(0, weight=1)

        MacWindowDots(card).grid(row=0, column=0, sticky="w", padx=22, pady=(18, 0))
        ctk.CTkLabel(card, text=title, text_color=theme.TEXT, font=theme.title_font(17, "bold")).grid(
            row=1, column=0, sticky="w", padx=22, pady=(14, 6)
        )
        ctk.CTkLabel(
            card,
            text=message,
            text_color=theme.MUTED,
            font=theme.font(13),
            wraplength=380,
            justify="left",
        ).grid(row=2, column=0, sticky="w", padx=22, pady=(0, 20))

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.grid(row=3, column=0, sticky="e", padx=22, pady=(0, 20))
        if confirm:
            ctk.CTkButton(
                buttons,
                text="Cancelar",
                command=self._cancel,
                fg_color=theme.INPUT,
                hover_color=theme.PANEL_SOFT,
                text_color=theme.TEXT,
                border_color=theme.BORDER,
                border_width=1,
                corner_radius=theme.RADIUS_LG,
                height=38,
                font=theme.font(12, "bold"),
            ).grid(row=0, column=0, padx=(0, 8))
            ctk.CTkButton(
                buttons,
                text="Confirmar",
                command=self._confirm,
                fg_color=accent,
                hover_color=theme.ACCENT_HOVER if accent == theme.ACCENT else accent,
                text_color=theme.ON_ACCENT,
                corner_radius=theme.RADIUS_LG,
                height=38,
                font=theme.font(12, "bold"),
            ).grid(row=0, column=1)
        else:
            ctk.CTkButton(
                buttons,
                text="OK",
                command=self._confirm,
                fg_color=accent,
                hover_color=theme.ACCENT_HOVER if accent == theme.ACCENT else accent,
                text_color=theme.ON_ACCENT,
                corner_radius=theme.RADIUS_LG,
                height=38,
                width=96,
                font=theme.font(12, "bold"),
            ).grid(row=0, column=0)

        self.bind("<Return>", lambda _event: self._confirm())
        self.bind("<Escape>", lambda _event: self._cancel())
        self.update_idletasks()
        width = max(320, self.winfo_reqwidth())
        height = self.winfo_reqheight()
        center_window(self, width, height)
        self.transient(self.master)
        self.grab_set()
        self.focus_force()

    def _confirm(self) -> None:
        self.result = True
        self.destroy()

    def _cancel(self) -> None:
        self.result = False
        self.destroy()


def show_error(title: str, message: str) -> None:
    dialog = _MessageDialog(title, message, "error")
    dialog.wait_window()


def show_info(title: str, message: str) -> None:
    dialog = _MessageDialog(title, message, "info")
    dialog.wait_window()


def ask_yes_no(title: str, message: str) -> bool:
    dialog = _MessageDialog(title, message, "question", confirm=True)
    dialog.wait_window()
    return dialog.result
