from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from app.ui import theme
from app.ui.icons import CondoLogo


class FloatingCard(ctk.CTkFrame):
    """Base elevated surface. Set glass=True for a soft gradient 'liquid glass' panel."""

    def __init__(self, master, glass: bool = False, tint: str | None = None, **kwargs) -> None:
        radius = kwargs.pop("corner_radius", theme.RADIUS)
        fg_color = kwargs.pop("fg_color", theme.PANEL)
        border_color = kwargs.pop("border_color", theme.SURFACE_BORDER)
        border_width = kwargs.pop("border_width", 1)
        super().__init__(
            master,
            fg_color="transparent" if glass else fg_color,
            border_color=border_color,
            border_width=border_width,
            corner_radius=radius,
            **kwargs,
        )
        self._glass = glass
        if glass:
            self._glass_base = theme.PANEL if fg_color == "transparent" else fg_color
            self._glass_tint = tint or theme.ACCENT
            self._glass_radius = radius
            self._glass_image_ref = None
            self._bg_label = ctk.CTkLabel(self, text="")
            self._bg_label.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._bg_label.lower()
            self.bind("<Configure>", self._on_glass_configure, add="+")

    def _on_glass_configure(self, event) -> None:
        width, height = int(event.width), int(event.height)
        if width < 4 or height < 4:
            return
        image = theme.glass_image(
            width, height, radius=self._glass_radius, base_hex=self._glass_base, tint_hex=self._glass_tint
        )
        self._glass_image_ref = image
        self._bg_label.configure(image=image)


class MacWindowDots(ctk.CTkFrame):
    def __init__(self, master, **kwargs) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        for column, color in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
            ctk.CTkFrame(self, width=11, height=11, fg_color=color, corner_radius=8).grid(
                row=0, column=column, padx=(0, 7)
            )


class StatusBadge(ctk.CTkFrame):
    """Small pill badge used for both unit and fiscalização status vocabularies."""

    def __init__(self, master, text: str, color: str, background: str, **kwargs) -> None:
        super().__init__(master, fg_color=background, corner_radius=theme.RADIUS_LG, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text=text,
            text_color=color,
            font=theme.caption_font(11, "bold"),
        ).grid(row=0, column=0, padx=(12, 12), pady=(4, 4))

    @classmethod
    def for_unit_status(cls, master, status: str) -> "StatusBadge":
        return cls(master, status.upper(), theme.status_color(status), theme.status_background(status))

    @classmethod
    def for_inspection_status(cls, master, status: str) -> "StatusBadge":
        return cls(
            master,
            theme.inspection_status_label(status),
            theme.inspection_status_color(status),
            theme.inspection_status_background(status),
        )


class SectionHeader(ctk.CTkFrame):
    """Consistent title + optional subtitle header used at the top of dialogs/pages."""

    def __init__(self, master, title: str, subtitle: str | None = None, **kwargs) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        MacWindowDots(self).grid(row=0, column=0, sticky="w", pady=(0, 14))
        ctk.CTkLabel(self, text=title, font=theme.title_font(24, "bold"), text_color=theme.TEXT).grid(
            row=1, column=0, sticky="w"
        )
        if subtitle:
            ctk.CTkLabel(self, text=subtitle, font=theme.font(12), text_color=theme.MUTED).grid(
                row=2, column=0, sticky="w", pady=(2, 0)
            )


class Sidebar(FloatingCard):
    """Nav rail. `items` lets call sites describe entries without editing this file."""

    DEFAULT_ITEMS: tuple[tuple[str, str, str], ...] = (
        ("01", "Dashboard", "dashboard"),
        ("02", "Unidades", "units"),
        ("03", "Condominios", "condominiums"),
        ("04", "Fiscalizacoes", "inspections"),
        ("05", "Regras", "irregularity_rules"),
        ("06", "Usuarios", "users"),
        ("07", "Importar", "import"),
        ("08", "Exportar", "export"),
        ("09", "Backup", "backup"),
        ("10", "Ajustes", "settings"),
    )

    def __init__(
        self,
        master,
        actions: dict[str, Callable[[], None]],
        active: str = "units",
        items: tuple[tuple[str, str, str], ...] | None = None,
    ) -> None:
        super().__init__(
            master, glass=True, tint=theme.ACCENT, fg_color=theme.SIDEBAR, border_color=theme.SURFACE_BORDER,
            width=theme.SIDEBAR_WIDTH,
        )
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)

        MacWindowDots(self).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 10))

        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.grid(row=1, column=0, sticky="ew", padx=18, pady=(4, 22))
        brand.grid_columnconfigure(1, weight=1)
        CondoLogo(brand, size=46, compact=True).grid(row=0, column=0, rowspan=2, sticky="w")
        ctk.CTkLabel(
            brand,
            text="CondoBase",
            text_color=theme.TEXT,
            font=theme.title_font(20, "bold"),
        ).grid(row=0, column=1, sticky="w", padx=(11, 0))
        ctk.CTkLabel(
            brand,
            text="Desktop local",
            text_color=theme.MUTED,
            font=theme.font(11),
        ).grid(row=1, column=1, sticky="w", padx=(11, 0), pady=(2, 0))

        for index, (icon, label, key) in enumerate(items or self.DEFAULT_ITEMS, start=2):
            command = actions.get(key)
            is_active = key == active
            button = ctk.CTkButton(
                self,
                text=f"{icon}   {label}",
                anchor="w",
                height=42,
                command=command or (lambda: None),
                state="normal" if command or is_active else "disabled",
                fg_color=theme.PANEL if is_active else "transparent",
                hover_color=theme.PANEL_SOFT,
                text_color=theme.TEXT if is_active or command else theme.SUBTLE,
                font=theme.font(12, "bold" if is_active else None),
                corner_radius=theme.RADIUS,
                border_color=theme.SURFACE_BORDER if is_active else theme.SIDEBAR,
                border_width=1 if is_active else 0,
            )
            button.grid(row=index, column=0, sticky="ew", padx=14, pady=(0, 8))

        ctk.CTkLabel(
            self,
            text="DESKTOP LOCAL - OFFLINE FIRST",
            text_color=theme.SUBTLE,
            font=theme.data_font(10),
        ).grid(row=99, column=0, sticky="sw", padx=18, pady=18)
        self.grid_rowconfigure(98, weight=1)


class TopMetricCard(FloatingCard):
    def __init__(self, master, title: str, color: str) -> None:
        super().__init__(master, fg_color=theme.PANEL, border_color=theme.SURFACE_BORDER)
        self.grid_columnconfigure(0, weight=1)
        self.value_var = ctk.StringVar(value="0")
        ctk.CTkLabel(self, text=theme.track(title), text_color=theme.MUTED, font=theme.font(10)).grid(
            row=0, column=0, sticky="w", padx=18, pady=(15, 0)
        )
        ctk.CTkLabel(self, textvariable=self.value_var, text_color=color, font=theme.metric_font(30)).grid(
            row=1, column=0, sticky="w", padx=18, pady=(0, 15)
        )

    def set_value(self, value: int) -> None:
        self.value_var.set(str(value))


class FilterChip(ctk.CTkButton):
    def __init__(self, master, text: str, command: Callable[[], None], active: bool = False) -> None:
        super().__init__(
            master,
            text=text,
            command=command,
            height=30,
            fg_color=theme.ACCENT if active else theme.PANEL_ALT,
            hover_color=theme.ACCENT_HOVER if active else theme.PANEL_SOFT,
            text_color=theme.ON_ACCENT if active else theme.TEXT,
            border_color=theme.ACCENT if active else theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            font=theme.font(11, "bold" if active else None),
        )


class SearchPanel(FloatingCard):
    def __init__(
        self,
        master,
        search_var: ctk.StringVar,
        condominium_var: ctk.StringVar,
        status_var: ctk.StringVar,
        on_search: Callable[[], None],
        on_clear: Callable[[], None],
        status_values: list[str],
    ) -> None:
        super().__init__(master, border_color=theme.SURFACE_BORDER)
        self.search_var = search_var
        self.condominium_var = condominium_var
        self.status_var = status_var
        self.on_search = on_search
        self.on_clear = on_clear
        self.status_values = status_values
        self.condominiums = ["Todos"]
        self.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            self,
            textvariable=search_var,
            height=48,
            placeholder_text="Pesquisar por quadra, lote, rua, morador, proprietario, locador...",
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS_LG,
            text_color=theme.TEXT,
            placeholder_text_color=theme.MUTED,
            font=theme.font(13),
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 10))
        self.search_entry.bind("<Return>", lambda _event: on_search())
        self.search_entry.bind("<FocusIn>", lambda _event: self.search_entry.configure(border_color=theme.ACCENT))
        self.search_entry.bind("<FocusOut>", lambda _event: self.search_entry.configure(border_color=theme.BORDER))

        ctk.CTkButton(
            self,
            text="Pesquisar",
            width=122,
            height=48,
            command=on_search,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color=theme.ON_ACCENT,
            font=theme.font(12, "bold"),
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=1, padx=(0, 8), pady=(16, 10))
        ctk.CTkButton(
            self,
            text="Limpar",
            width=92,
            height=48,
            command=on_clear,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            font=theme.font(12, "bold"),
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=2, padx=(0, 16), pady=(16, 10))

        self.status_chip_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.status_chip_frame.grid(row=1, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 6))
        self.condo_chip_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.condo_chip_frame.grid(row=2, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 16))
        self._render_status_chips()
        self._render_condo_chips()

    def set_condominiums(self, values: list[str]) -> None:
        self.condominiums = values
        self._render_condo_chips()

    def refresh_chips(self) -> None:
        self._render_status_chips()
        self._render_condo_chips()

    def _render_status_chips(self) -> None:
        for child in self.status_chip_frame.winfo_children():
            child.destroy()
        ctk.CTkLabel(
            self.status_chip_frame,
            text="STATUS",
            text_color=theme.SUBTLE,
            font=theme.data_font(10),
        ).grid(row=0, column=0, padx=(0, 8))
        for index, value in enumerate(self.status_values, start=1):
            chip = FilterChip(
                self.status_chip_frame,
                value,
                command=lambda selected=value: self._select_status(selected),
                active=self.status_var.get() == value,
            )
            chip.grid(row=0, column=index, padx=(0, 6), pady=2)

    def _render_condo_chips(self) -> None:
        for child in self.condo_chip_frame.winfo_children():
            child.destroy()
        ctk.CTkLabel(
            self.condo_chip_frame,
            text="CONDOMINIO",
            text_color=theme.SUBTLE,
            font=theme.data_font(10),
        ).grid(row=0, column=0, padx=(0, 8))
        for index, value in enumerate(self.condominiums[:8], start=1):
            chip = FilterChip(
                self.condo_chip_frame,
                value,
                command=lambda selected=value: self._select_condominium(selected),
                active=self.condominium_var.get() == value,
            )
            chip.grid(row=0, column=index, padx=(0, 6), pady=2)

    def _select_status(self, value: str) -> None:
        self.status_var.set(value)
        self.refresh_chips()
        self.on_search()

    def _select_condominium(self, value: str) -> None:
        self.condominium_var.set(value)
        self.refresh_chips()
        self.on_search()


class ActionButton(ctk.CTkButton):
    def __init__(self, master, text: str, command: Callable[[], None], variant: str = "secondary") -> None:
        colors = {
            "primary": (theme.ACCENT, theme.ACCENT_HOVER, theme.ON_ACCENT, theme.ACCENT),
            "secondary": (theme.INPUT, theme.PANEL_SOFT, theme.TEXT, theme.BORDER),
            "success": (theme.SUCCESS, "#30D158", theme.ON_ACCENT, theme.SUCCESS),
            "danger": (theme.DANGER_SOFT, "#FFE4E2", theme.DANGER, "#FFD0CC"),
            "purple": (theme.PURPLE, theme.PURPLE_HOVER, theme.ON_ACCENT, theme.PURPLE),
        }
        fg, hover, text_color, border = colors.get(variant, colors["secondary"])
        super().__init__(
            master,
            text=text,
            command=command,
            height=38,
            fg_color=fg,
            hover_color=hover,
            text_color=text_color,
            border_color=border,
            border_width=1,
            font=theme.font(12, "bold"),
            corner_radius=theme.RADIUS_LG,
        )


class EmptyState(FloatingCard):
    def __init__(
        self,
        master,
        title: str,
        message: str,
        primary_text: str,
        primary_command: Callable[[], None],
        secondary_text: str,
        secondary_command: Callable[[], None],
    ) -> None:
        super().__init__(master, glass=True, tint=theme.ACCENT)
        self.grid_columnconfigure(0, weight=1)
        CondoLogo(self, size=64).grid(row=0, column=0, pady=(34, 12))
        ctk.CTkLabel(self, text=title, text_color=theme.TEXT, font=theme.title_font(20, "bold")).grid(
            row=1, column=0, pady=(0, 6)
        )
        ctk.CTkLabel(self, text=message, text_color=theme.MUTED, font=theme.font(12)).grid(
            row=2, column=0, pady=(0, 20)
        )
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=3, column=0, pady=(0, 34))
        ActionButton(buttons, primary_text, primary_command, "primary").grid(row=0, column=0, padx=5)
        ActionButton(buttons, secondary_text, secondary_command, "secondary").grid(row=0, column=1, padx=5)
