from __future__ import annotations

import tkinter.font as tkfont
from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw

TITLE_FONT_CANDIDATES = [
    "SF Pro Display",
    "SF Pro Text",
    ".AppleSystemUIFont",
    "Segoe UI Variable Display",
    "Segoe UI",
    "Helvetica Neue",
]
DATA_FONT_CANDIDATES = ["SF Mono", "Cascadia Mono", "JetBrains Mono", "Consolas"]
FALLBACK_UI_FONT = "Segoe UI"
FALLBACK_DATA_FONT = "Consolas"

TITLE_FONT_FAMILY = TITLE_FONT_CANDIDATES[0]
DATA_FONT_FAMILY = DATA_FONT_CANDIDATES[0]

# --- Surfaces (elevation scale, lightest/farthest to closest/brightest) ---
BG = "#F3F6FB"
CANVAS = BG
SIDEBAR = "#F7FAFF"
PANEL = "#FCFDFF"
PANEL_ALT = "#F6F9FE"
PANEL_SOFT = "#EDF3FB"
INPUT = "#FFFFFF"
BORDER = "#DEE7F4"
BORDER_FOCUS = "#007AFF"
SURFACE_BORDER = "#FFFFFF"
HAIRLINE = "#E7EEF7"
GLOW_LINE = "#CFE4FF"

# --- Text ---
TEXT = "#161F30"
MUTED = "#61708A"
SUBTLE = "#8996AC"
ON_ACCENT = "#FFFFFF"

# --- Accent / semantic ---
ACCENT = "#0A84FF"
ACCENT_DARK = "#0A5FC2"
ACCENT_HOVER = "#2E93FF"
ACCENT_SOFT = "#E6F1FF"
PURPLE = "#AF52DE"
PURPLE_HOVER = "#BF5AF2"
AMETHYST_SOFT = "#F5E9FF"
SUCCESS = "#22C55E"
SUCCESS_SOFT = "#E6F9EE"
WARNING = "#FF9F0A"
WARNING_SOFT = "#FFF4E1"
DANGER = "#FF3B30"
DANGER_SOFT = "#FFEBEA"
GRAY = "#8A95A7"
GRAY_SOFT = "#EEF1F6"
ORANGE = "#FF9500"

# --- Spacing scale (px) ---
SPACE_XS = 4
SPACE_SM = 8
SPACE_MD = 14
SPACE_LG = 20
SPACE_XL = 32
SPACE_XXL = 48

# --- Radius scale ---
RADIUS_SM = 16
RADIUS = 24
RADIUS_LG = 30
RADIUS_XL = 36
SIDEBAR_WIDTH = 244
PAGE_PAD = 14
ROW_HEIGHT = 58

# Unit status vocabulary
STATUS_COLORS = {
    "ativo": ACCENT,
    "inativo": DANGER,
    "alugado": "#9B5DE5",
    "vazio": GRAY,
    "reservado": WARNING,
    "em obra": ORANGE,
    "em_revisao": PURPLE_HOVER,
    "em revisão": PURPLE_HOVER,
}

STATUS_BG = {
    "ativo": "#E9F8EF",
    "inativo": "#FFF0EF",
    "alugado": "#F1E8FF",
    "vazio": "#EEF2F7",
    "reservado": "#FFF7E5",
    "em obra": "#FFF2E0",
    "em_revisao": "#F6EAFE",
    "em revisão": "#F6EAFE",
}

# Fiscalizacao (inspection) status vocabulary - distinct namespace from unit status
INSPECTION_STATUS_COLORS = {
    "rascunho": GRAY,
    "notificacao_gerada": ACCENT,
    "enviada": PURPLE,
    "aguardando_regularizacao": WARNING,
    "regularizada": SUCCESS,
    "reincidente": DANGER,
    "arquivada": SUBTLE,
}

INSPECTION_STATUS_BG = {
    "rascunho": GRAY_SOFT,
    "notificacao_gerada": ACCENT_SOFT,
    "enviada": AMETHYST_SOFT,
    "aguardando_regularizacao": WARNING_SOFT,
    "regularizada": SUCCESS_SOFT,
    "reincidente": DANGER_SOFT,
    "arquivada": PANEL_SOFT,
}

INSPECTION_STATUS_LABELS = {
    "rascunho": "Rascunho",
    "notificacao_gerada": "Notificação gerada",
    "enviada": "Enviada",
    "aguardando_regularizacao": "Aguardando regularização",
    "regularizada": "Regularizada",
    "reincidente": "Reincidente",
    "arquivada": "Arquivada",
}


def setup_theme() -> None:
    global TITLE_FONT_FAMILY, DATA_FONT_FAMILY
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    available = set(tkfont.families())
    TITLE_FONT_FAMILY = _first_available(TITLE_FONT_CANDIDATES, available, FALLBACK_UI_FONT)
    DATA_FONT_FAMILY = _first_available(DATA_FONT_CANDIDATES, available, FALLBACK_DATA_FONT)


def _first_available(candidates: list[str], available: set[str], fallback: str) -> str:
    for candidate in candidates:
        if candidate in available:
            return candidate
    return fallback


def font(size: int = 12, weight: str | None = None) -> ctk.CTkFont:
    return ctk.CTkFont(family=TITLE_FONT_FAMILY, size=size, weight=weight)


def data_font(size: int = 12, weight: str | None = None) -> ctk.CTkFont:
    return ctk.CTkFont(family=DATA_FONT_FAMILY, size=size, weight=weight)


def title_font(size: int = 18, weight: str | None = "bold") -> ctk.CTkFont:
    return ctk.CTkFont(family=TITLE_FONT_FAMILY, size=size, weight=weight)


def subtitle_font(size: int = 14, weight: str | None = None) -> ctk.CTkFont:
    return ctk.CTkFont(family=TITLE_FONT_FAMILY, size=size, weight=weight)


def caption_font(size: int = 11, weight: str | None = None) -> ctk.CTkFont:
    return ctk.CTkFont(family=TITLE_FONT_FAMILY, size=size, weight=weight)


def metric_font(size: int = 32) -> ctk.CTkFont:
    return ctk.CTkFont(family=TITLE_FONT_FAMILY, size=size, weight="bold")


def track(text: str) -> str:
    return text.upper()


def status_color(status: str) -> str:
    return STATUS_COLORS.get(status.casefold(), GRAY)


def status_background(status: str) -> str:
    return STATUS_BG.get(status.casefold(), PANEL_SOFT)


def inspection_status_color(status: str) -> str:
    return INSPECTION_STATUS_COLORS.get(status.casefold(), GRAY)


def inspection_status_background(status: str) -> str:
    return INSPECTION_STATUS_BG.get(status.casefold(), PANEL_SOFT)


def inspection_status_label(status: str) -> str:
    return INSPECTION_STATUS_LABELS.get(status.casefold(), status.replace("_", " ").title())


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


@lru_cache(maxsize=64)
def _glass_image(width: int, height: int, radius: int, base_hex: str, tint_hex: str) -> Image.Image:
    """Render a soft vertical-gradient rounded panel with a light top highlight.

    CustomTkinter frames only support flat fills, so a real glassmorphism
    surface (gradient + soft highlight) is pre-rendered once per size/color
    combination with Pillow and cached, then displayed as a CTkImage behind
    the widget's grid-managed children.
    """
    width = max(width, 2)
    height = max(height, 2)
    base = _hex_to_rgb(base_hex)
    tint = _hex_to_rgb(tint_hex)

    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))

    # Build a 1px-wide vertical gradient column (cheap: `height` iterations)
    # and let Pillow's C-level resize stretch it to full width, instead of a
    # pure-Python width*height putpixel loop (which would be visibly slow
    # for anything larger than a small card).
    column = Image.new("RGBA", (1, height))
    for y in range(height):
        blend = (y / max(height - 1, 1)) * 0.12
        r = int(base[0] * (1 - blend) + tint[0] * blend)
        g = int(base[1] * (1 - blend) + tint[1] * blend)
        b = int(base[2] * (1 - blend) + tint[2] * blend)
        column.putpixel((0, y), (r, g, b, 255))
    gradient = column.resize((width, height), Image.BILINEAR)

    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), radius=radius, fill=255)
    image.paste(gradient, (0, 0), mask)

    highlight = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    highlight_height = max(int(height * 0.42), 1)
    highlight_draw = ImageDraw.Draw(highlight)
    highlight_draw.rounded_rectangle(
        (1, 1, width - 2, highlight_height),
        radius=max(radius - 4, 4),
        fill=(255, 255, 255, 26),
    )
    image = Image.alpha_composite(image, highlight)

    border = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        (0, 0, width - 1, height - 1), radius=radius, outline=(255, 255, 255, 235), width=1
    )
    image = Image.alpha_composite(image, border)
    return image


def glass_image(width: int, height: int, radius: int = RADIUS, base_hex: str = PANEL, tint_hex: str = ACCENT) -> ctk.CTkImage:
    rendered = _glass_image(int(width), int(height), int(radius), base_hex, tint_hex)
    return ctk.CTkImage(light_image=rendered, dark_image=rendered, size=(rendered.width, rendered.height))
