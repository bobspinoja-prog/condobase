from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from app.models import Unit
from app.services.inspection_service import InspectionService
from app.services.outlook_service import OutlookService, OutlookUnavailableError
from app.session import SessionManager
from app.ui import theme
from app.ui.components import ActionButton, FloatingCard, MacWindowDots, StatusBadge
from app.ui.dialogs import ask_yes_no, center_window, show_error, show_info
from app.utils.errors import DesktopApiError

logger = logging.getLogger(__name__)

# Mirrors backend/app/services/inspection_service.py::ALLOWED_STATUS_TRANSITIONS -
# duplicated here only to populate the "next status" picker; the backend is still
# the authority and re-validates every transition.
ALLOWED_STATUS_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "rascunho": ("notificacao_gerada", "arquivada"),
    "notificacao_gerada": ("enviada", "arquivada"),
    "enviada": ("aguardando_regularizacao", "arquivada"),
    "aguardando_regularizacao": ("regularizada", "reincidente", "arquivada"),
    "reincidente": ("aguardando_regularizacao", "regularizada", "arquivada"),
    "regularizada": ("arquivada",),
    "arquivada": (),
}


class InspectionFormDialog(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        service: InspectionService,
        session: SessionManager,
        unit: Unit,
        on_saved: Callable[[], None],
        inspection: dict | None = None,
    ) -> None:
        super().__init__(master)
        self.service = service
        self.session = session
        self.unit = unit
        self.on_saved = on_saved
        self.inspection = inspection

        self.rules: list[dict] = []
        self.rule_vars: dict[int, ctk.BooleanVar] = {}
        self.note_entries: dict[int, ctk.CTkEntry] = {}
        self.photos: list[dict] = inspection.get("photos") if inspection else []
        self.next_status_var = ctk.StringVar(value="")

        self.title("Editar fiscalizacao" if inspection else "Nova fiscalizacao")
        self.configure(fg_color=theme.BG)
        center_window(self, 820, 800)
        self.minsize(720, 700)
        self.transient(master)
        self.grab_set()

        if not self._load_rules():
            self.after(100, self.destroy)
            return

        self._build()
        if inspection:
            self._load_inspection_state()
        self._update_button_states()

    def _load_rules(self) -> bool:
        try:
            self.rules = self.service.list_rules(active_only=True)
        except DesktopApiError as exc:
            show_error("Fiscalizacao", exc.message)
            return False
        if not self.rules:
            show_error("Fiscalizacao", "Cadastre ao menos uma regra de irregularidade antes de fiscalizar.")
            return False
        return True

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color=theme.BG)
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 10))
        header.grid_columnconfigure(0, weight=1)
        MacWindowDots(header).grid(row=0, column=0, sticky="w", pady=(0, 14))
        title = "Editar fiscalizacao" if self.inspection else "Nova fiscalizacao"
        ctk.CTkLabel(header, text=title, font=theme.title_font(24, "bold"), text_color=theme.TEXT).grid(
            row=1, column=0, sticky="w"
        )
        unit_label = f"{self.unit.condominium} - Quadra {self.unit.block_letter} - Lote {self.unit.lot_number}"
        ctk.CTkLabel(header, text=unit_label, font=theme.font(12), text_color=theme.MUTED).grid(
            row=2, column=0, sticky="w", pady=(2, 0)
        )
        self.status_holder = ctk.CTkFrame(header, fg_color="transparent")
        self.status_holder.grid(row=1, column=1, rowspan=2, sticky="e")

        scroll = ctk.CTkScrollableFrame(self, fg_color=theme.BG)
        scroll.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 12))
        scroll.grid_columnconfigure(0, weight=1)

        self._checklist_section(scroll).grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self._observations_section(scroll).grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self._photos_section(scroll).grid(row=2, column=0, sticky="ew", pady=(0, 10))
        self._status_section(scroll).grid(row=3, column=0, sticky="ew", pady=(0, 10))
        self.notification_section = self._notification_section(scroll)
        self.notification_section.grid(row=4, column=0, sticky="ew", pady=(0, 10))

        footer = ctk.CTkFrame(self, fg_color=theme.BG)
        footer.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 20))
        footer.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            footer,
            text="Fechar",
            command=self.destroy,
            fg_color=theme.INPUT,
            hover_color=theme.PANEL_SOFT,
            text_color=theme.TEXT,
            border_color=theme.BORDER,
            border_width=1,
            font=theme.font(12, "bold"),
            height=42,
            corner_radius=theme.RADIUS_LG,
        ).grid(row=0, column=1, padx=(0, 8))

        self.save_button = ActionButton(footer, "Salvar rascunho", self._save, "primary")
        self.save_button.grid(row=0, column=2)

    def _checklist_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Irregularidades constatadas")
        by_category: dict[str, list[dict]] = {}
        for rule in self.rules:
            by_category.setdefault(rule.get("category") or "Geral", []).append(rule)

        row = 1
        for category in sorted(by_category):
            ctk.CTkLabel(frame, text=category, text_color=theme.SUBTLE, font=theme.data_font(10, "bold")).grid(
                row=row, column=0, columnspan=2, sticky="w", padx=14, pady=(8, 2)
            )
            row += 1
            for rule in by_category[category]:
                rule_id = int(rule["id"])
                var = ctk.BooleanVar(value=False)
                self.rule_vars[rule_id] = var
                ctk.CTkCheckBox(
                    frame,
                    text=rule.get("title", ""),
                    variable=var,
                    text_color=theme.TEXT,
                    fg_color=theme.ACCENT,
                    hover_color=theme.ACCENT_HOVER,
                    border_color=theme.BORDER,
                    font=theme.font(12),
                ).grid(row=row, column=0, sticky="w", padx=(24, 8), pady=4)
                note_entry = ctk.CTkEntry(
                    frame,
                    placeholder_text="Observacao (opcional)",
                    fg_color=theme.INPUT,
                    border_color=theme.BORDER,
                    text_color=theme.TEXT,
                    font=theme.font(11),
                    corner_radius=theme.RADIUS_LG,
                    height=30,
                )
                note_entry.grid(row=row, column=1, sticky="ew", padx=(8, 14), pady=4)
                self.note_entries[rule_id] = note_entry
                row += 1
        frame.grid_columnconfigure(1, weight=1)
        return frame

    def _observations_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Observacoes")
        self.observations_box = ctk.CTkTextbox(
            frame,
            height=90,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS,
            text_color=theme.TEXT,
            font=theme.font(12),
        )
        self.observations_box.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14, pady=(4, 14))
        return frame

    def _photos_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Fotos")
        self.photos_list_frame = ctk.CTkFrame(frame, fg_color="transparent")
        self.photos_list_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14, pady=(4, 8))
        self.photos_list_frame.grid_columnconfigure(0, weight=1)
        self._render_photos()

        actions = ctk.CTkFrame(frame, fg_color="transparent")
        actions.grid(row=2, column=0, columnspan=2, sticky="w", padx=14, pady=(0, 14))
        self.add_photo_button = ActionButton(actions, "Adicionar foto", self._add_photo)
        self.add_photo_button.grid(row=0, column=0, padx=(0, 6))
        self.ai_suggest_button = ActionButton(actions, "Sugerir com IA", self._suggest_ai, "purple")
        self.ai_suggest_button.grid(row=0, column=1)
        return frame

    def _render_photos(self) -> None:
        for child in self.photos_list_frame.winfo_children():
            child.destroy()
        if not self.photos:
            ctk.CTkLabel(
                self.photos_list_frame, text="Nenhuma foto anexada.", text_color=theme.MUTED, font=theme.font(11)
            ).grid(row=0, column=0, sticky="w")
            return
        for row, photo in enumerate(self.photos):
            line = ctk.CTkFrame(self.photos_list_frame, fg_color="transparent")
            line.grid(row=row, column=0, sticky="ew", pady=2)
            line.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                line, text=photo.get("original_filename", ""), text_color=theme.TEXT, font=theme.font(11)
            ).grid(row=0, column=0, sticky="w")
            ctk.CTkButton(
                line,
                text="Remover",
                width=70,
                height=24,
                command=lambda p=photo: self._remove_photo(p),
                fg_color=theme.DANGER_SOFT,
                hover_color="#FFE4E2",
                text_color=theme.DANGER,
                font=theme.font(10, "bold"),
                corner_radius=theme.RADIUS_LG,
            ).grid(row=0, column=1, padx=(8, 0))

    def _status_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Status")
        self.status_combo = ctk.CTkComboBox(
            frame,
            values=[],
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
            text_color=theme.TEXT,
            font=theme.font(12),
            corner_radius=theme.RADIUS_LG,
            variable=self.next_status_var,
        )
        self.status_combo.grid(row=1, column=0, sticky="ew", padx=14, pady=(4, 8))
        ActionButton(frame, "Atualizar status", self._update_status).grid(
            row=1, column=1, sticky="w", padx=(8, 14), pady=(4, 8)
        )
        frame.grid_columnconfigure(1, weight=0)
        return frame

    def _notification_section(self, master) -> ctk.CTkFrame:
        frame = self._section(master, "Notificacao")
        self.notification_preview = ctk.CTkTextbox(
            frame,
            height=140,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=theme.RADIUS,
            text_color=theme.TEXT,
            font=theme.font(11),
        )
        self.notification_preview.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14, pady=(4, 8))
        self.notification_preview.configure(state="disabled")

        actions = ctk.CTkFrame(frame, fg_color="transparent")
        actions.grid(row=2, column=0, columnspan=2, sticky="w", padx=14, pady=(0, 14))
        self.generate_notification_button = ActionButton(
            actions, "Gerar notificacao", self._generate_notification, "primary"
        )
        self.generate_notification_button.grid(row=0, column=0, padx=(0, 6))
        self.outlook_button = ActionButton(actions, "Criar rascunho no Outlook", self._create_outlook_draft, "success")
        self.outlook_button.grid(row=0, column=1)
        return frame

    def _section(self, master, title: str) -> ctk.CTkFrame:
        frame = FloatingCard(master)
        frame.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(frame, text=theme.track(title), font=theme.data_font(10, "bold"), text_color=theme.MUTED).grid(
            row=0, column=0, sticky="w", padx=14, pady=(12, 8)
        )
        ctk.CTkFrame(frame, fg_color=theme.BORDER, height=1).grid(
            row=0, column=1, sticky="ew", padx=(10, 14), pady=(12, 8)
        )
        return frame

    def _load_inspection_state(self) -> None:
        if not self.inspection:
            return
        for item in self.inspection.get("items", []):
            rule_id = item.get("irregularity_rule_id")
            if rule_id in self.rule_vars:
                self.rule_vars[rule_id].set(True)
            if rule_id in self.note_entries and item.get("note"):
                self.note_entries[rule_id].insert(0, item["note"])
        if self.observations_box and self.inspection.get("observations"):
            self.observations_box.insert("1.0", self.inspection["observations"])
        self._render_status_badge()
        self._render_notification_preview()
        try:
            self.photos = self.service.list_photos(self.inspection["id"])
        except DesktopApiError:
            self.photos = []
        self._render_photos()

    def _render_status_badge(self) -> None:
        for child in self.status_holder.winfo_children():
            child.destroy()
        status = (self.inspection or {}).get("status", "rascunho")
        StatusBadge.for_inspection_status(self.status_holder, status).grid(row=0, column=0)
        next_options = list(ALLOWED_STATUS_TRANSITIONS.get(status, ()))
        self.status_combo.configure(values=[theme.inspection_status_label(s) for s in next_options])
        self._status_options = next_options
        if next_options:
            self.status_combo.set(theme.inspection_status_label(next_options[0]))
        else:
            self.status_combo.set("")

    def _render_notification_preview(self) -> None:
        self.notification_preview.configure(state="normal")
        self.notification_preview.delete("1.0", "end")
        try:
            notifications = self.service.list_notifications(self.inspection["id"]) if self.inspection else []
        except DesktopApiError:
            notifications = []
        if notifications:
            latest = notifications[0]
            self._last_notification = latest
            text = f"Assunto: {latest.get('subject', '')}\n\n{latest.get('body_text', '')}"
            self.notification_preview.insert("1.0", text)
        else:
            self._last_notification = None
        self.notification_preview.configure(state="disabled")

    def _update_button_states(self) -> None:
        has_inspection = self.inspection is not None
        can_edit = self.session.can("inspections.edit") or self.session.can("inspections.create")
        can_photos = self.session.can("inspections.manage_photos")
        can_notify = self.session.can("inspections.generate_notification")

        self.add_photo_button.configure(state="normal" if has_inspection and can_photos else "disabled")
        self.ai_suggest_button.configure(
            state="normal" if has_inspection and can_photos and self.photos else "disabled"
        )
        self.generate_notification_button.configure(state="normal" if has_inspection and can_notify else "disabled")
        self.outlook_button.configure(
            state="normal" if has_inspection and getattr(self, "_last_notification", None) else "disabled"
        )
        self.save_button.configure(state="normal" if can_edit else "disabled")
        if has_inspection:
            self.status_combo.configure(state="normal" if can_edit and self._status_options else "disabled")
        else:
            self.status_combo.configure(state="disabled")

    def _collect_items(self) -> list[dict]:
        items = []
        for rule_id, var in self.rule_vars.items():
            if var.get():
                note = self.note_entries[rule_id].get().strip() or None
                items.append({"irregularity_rule_id": rule_id, "note": note})
        return items

    def _save(self) -> None:
        observations = self.observations_box.get("1.0", "end").strip() or None
        items = self._collect_items()
        try:
            if self.inspection is None:
                data = {"unit_id": self.unit.id, "observations": observations, "items": items}
                self.inspection = self.service.create_inspection(data)
                show_info("CondoBase", "Fiscalizacao registrada como rascunho.")
            else:
                data = {"observations": observations, "items": items}
                self.inspection = self.service.update_inspection(self.inspection["id"], data)
                show_info("CondoBase", "Fiscalizacao atualizada.")
        except DesktopApiError as exc:
            show_error("Fiscalizacao", exc.message)
            return

        self._render_status_badge()
        self._render_notification_preview()
        self._update_button_states()
        self.on_saved()

    def _add_photo(self) -> None:
        if not self.inspection:
            return
        filenames = filedialog.askopenfilenames(
            title="Selecionar fotos",
            filetypes=[("Imagens", "*.jpg *.jpeg *.png"), ("Todos os arquivos", "*.*")],
        )
        for filename in filenames:
            try:
                self.service.upload_photo(self.inspection["id"], Path(filename))
            except DesktopApiError as exc:
                show_error("Fiscalizacao", exc.message)
                return
        try:
            self.photos = self.service.list_photos(self.inspection["id"])
        except DesktopApiError as exc:
            show_error("Fiscalizacao", exc.message)
            return
        self._render_photos()
        self._update_button_states()

    def _remove_photo(self, photo: dict) -> None:
        if not self.inspection:
            return
        if not ask_yes_no("Remover foto", "Deseja remover esta foto?"):
            return
        try:
            self.service.delete_photo(self.inspection["id"], photo["id"])
            self.photos = self.service.list_photos(self.inspection["id"])
        except DesktopApiError as exc:
            show_error("Fiscalizacao", exc.message)
            return
        self._render_photos()
        self._update_button_states()

    def _suggest_ai(self) -> None:
        if not self.inspection:
            return
        try:
            suggestions = self.service.suggest_ai(self.inspection["id"])
        except DesktopApiError as exc:
            show_error("Sugestao por IA", exc.message)
            return
        if not suggestions:
            show_info("Sugestao por IA", "Nenhuma sugestao retornada para estas fotos.")
            return
        applied = 0
        for suggestion in suggestions:
            rule_id = suggestion.get("irregularity_rule_id")
            if rule_id in self.rule_vars and not self.rule_vars[rule_id].get():
                self.rule_vars[rule_id].set(True)
                applied += 1
        show_info(
            "Sugestao por IA",
            f"{applied} irregularidade(s) pre-marcada(s) com base nas fotos. Revise antes de salvar.",
        )

    def _update_status(self) -> None:
        if not self.inspection or not self._status_options:
            return
        label = self.next_status_var.get()
        try:
            index = [theme.inspection_status_label(s) for s in self._status_options].index(label)
        except ValueError:
            return
        new_status = self._status_options[index]
        try:
            self.inspection = self.service.set_status(self.inspection["id"], new_status)
        except DesktopApiError as exc:
            show_error("Fiscalizacao", exc.message)
            return
        self._render_status_badge()
        self._update_button_states()
        self.on_saved()

    def _generate_notification(self) -> None:
        if not self.inspection:
            return
        try:
            self.inspection = self.service.get_inspection(self.inspection["id"])
            self.service.generate_notification(self.inspection["id"])
            self.inspection = self.service.get_inspection(self.inspection["id"])
        except DesktopApiError as exc:
            show_error("Fiscalizacao", exc.message)
            return
        self._render_status_badge()
        self._render_notification_preview()
        self._update_button_states()
        show_info("CondoBase", "Notificacao gerada.")
        self.on_saved()

    def _create_outlook_draft(self) -> None:
        notification = getattr(self, "_last_notification", None)
        if not notification:
            return
        recipients = OutlookService.resolve_recipients(self.unit.as_dict())
        if not recipients:
            show_error("Outlook", "A unidade nao possui e-mail cadastrado.")
            return

        attachment_paths: list[Path] = []
        for photo in self.photos:
            # original_filename is user-supplied (comes from the upload's query param,
            # not just the local file picker) - strip it to a bare filename before
            # building a local path so a crafted value like "..\\..\\x.exe" can't
            # traverse outside the intended temp directory.
            safe_name = Path(str(photo["original_filename"])).name or "foto"
            local_name = f"{photo['id']}_{safe_name}"
            destination = Path.home() / "AppData" / "Local" / "Temp" / "CondoBase" / "fiscalizacao" / local_name
            try:
                self.service.download_photo(self.inspection["id"], photo["id"], destination)
                attachment_paths.append(destination)
            except DesktopApiError:
                logger.exception("Falha ao baixar foto para anexar no Outlook")

        try:
            OutlookService().create_draft(
                recipients, notification.get("subject", ""), notification.get("body_text", ""), attachment_paths
            )
        except OutlookUnavailableError as exc:
            show_error("Outlook", str(exc))
            return
        show_info("CondoBase", "Rascunho criado no Outlook para revisao.")
