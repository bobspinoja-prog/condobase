from __future__ import annotations

import customtkinter as ctk

from app.ui import theme
from app.ui.components import FloatingCard


class Toast(ctk.CTkToplevel):
    def __init__(self, master, title: str, message: str, kind: str = "info", duration_ms: int = 2800) -> None:
        super().__init__(master)
        self.overrideredirect(True)
        self.configure(fg_color="transparent")
        self.attributes("-topmost", True)

        colors = {
            "info": theme.ACCENT,
            "success": theme.SUCCESS,
            "warning": theme.WARNING,
            "error": theme.DANGER,
        }
        accent = colors.get(kind, theme.ACCENT)

        card = FloatingCard(self, glass=True, tint=accent, border_color=accent, corner_radius=theme.RADIUS)
        card.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(card, text=title, text_color=theme.TEXT, font=theme.font(12, "bold")).grid(
            row=0, column=0, sticky="w", padx=16, pady=(12, 2)
        )
        ctk.CTkLabel(card, text=message, text_color=theme.MUTED, font=theme.font(11), wraplength=320).grid(
            row=1, column=0, sticky="w", padx=16, pady=(0, 12)
        )

        self.update_idletasks()
        parent_x = master.winfo_rootx()
        parent_y = master.winfo_rooty()
        parent_w = master.winfo_width()
        width = max(320, self.winfo_reqwidth())
        height = self.winfo_reqheight()
        self.geometry(f"{width}x{height}+{parent_x + parent_w - width - 28}+{parent_y + 28}")
        self.after(duration_ms, self.destroy)


def show_toast(master, title: str, message: str, kind: str = "info") -> None:
    Toast(master, title, message, kind)
