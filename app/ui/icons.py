from __future__ import annotations

import customtkinter as ctk

from app.ui import theme


class CondoBaseLogo(ctk.CTkCanvas):
    def __init__(self, master, size: int = 40, compact: bool = False, **kwargs) -> None:
        canvas_bg = kwargs.pop("canvas_bg", theme.SIDEBAR if compact else theme.PANEL)
        super().__init__(
            master,
            width=size,
            height=size,
            bg=canvas_bg,
            highlightthickness=0,
            bd=0,
            **kwargs,
        )
        self.size = size
        self.render_logo()

    def render_logo(self) -> None:
        s = self.size
        self.delete("all")

        self._rounded_rect(s * 0.08, s * 0.1, s * 0.92, s * 0.94, s * 0.22, "#D7E8FF", "", 0)
        self._rounded_rect(s * 0.06, s * 0.06, s * 0.9, s * 0.9, s * 0.24, "#FFFFFF", theme.BORDER, 1)
        self._rounded_rect(s * 0.14, s * 0.14, s * 0.82, s * 0.82, s * 0.17, "#F4F8FF", "#D6E6FF", 1)

        blue = theme.ACCENT
        indigo = theme.PURPLE
        green = theme.SUCCESS
        muted = "#B8C7DA"

        grid_points = [
            (s * 0.24, s * 0.34),
            (s * 0.48, s * 0.24),
            (s * 0.72, s * 0.34),
            (s * 0.72, s * 0.58),
            (s * 0.48, s * 0.72),
            (s * 0.24, s * 0.58),
        ]
        self.create_polygon(grid_points, fill="#EAF4FF", outline="#C9DCF4", width=1)
        self.create_line(s * 0.24, s * 0.34, s * 0.48, s * 0.48, s * 0.72, s * 0.34, fill=muted, width=1)
        self.create_line(s * 0.48, s * 0.24, s * 0.48, s * 0.72, fill=muted, width=1)
        self.create_line(s * 0.24, s * 0.58, s * 0.48, s * 0.48, s * 0.72, s * 0.58, fill=muted, width=1)

        self.create_line(
            s * 0.66,
            s * 0.31,
            s * 0.42,
            s * 0.31,
            s * 0.31,
            s * 0.43,
            s * 0.31,
            s * 0.57,
            s * 0.42,
            s * 0.69,
            s * 0.66,
            s * 0.69,
            fill=blue,
            width=max(2, int(s * 0.07)),
            capstyle="round",
            joinstyle="round",
        )
        self.create_line(
            s * 0.66,
            s * 0.31,
            s * 0.72,
            s * 0.37,
            s * 0.72,
            s * 0.47,
            fill=indigo,
            width=max(2, int(s * 0.055)),
            capstyle="round",
            joinstyle="round",
        )

        r = s * 0.065
        cx, cy = s * 0.69, s * 0.58
        self.create_oval(cx - r * 1.8, cy - r * 1.8, cx + r * 1.8, cy + r * 1.8, fill="#DFF8EA", outline="")
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=green, outline="#FFFFFF", width=1)

    def _rounded_rect(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        radius: float,
        fill: str,
        outline: str,
        width: int,
    ) -> None:
        points = [
            x1 + radius,
            y1,
            x2 - radius,
            y1,
            x2,
            y1,
            x2,
            y1 + radius,
            x2,
            y2 - radius,
            x2,
            y2,
            x2 - radius,
            y2,
            x1 + radius,
            y2,
            x1,
            y2,
            x1,
            y2 - radius,
            x1,
            y1 + radius,
            x1,
            y1,
        ]
        self.create_polygon(points, smooth=True, splinesteps=24, fill=fill, outline=outline, width=width)


class CondoLogo(CondoBaseLogo):
    pass
