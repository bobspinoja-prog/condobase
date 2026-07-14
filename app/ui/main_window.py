from __future__ import annotations

import logging
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from app.api_client import ApiClient
from app.config import APP_NAME, APP_SUBTITLE, BACKUPS_DIR, EXPORTS_DIR, STATUS_OPTIONS, resource_path
from app.models import Unit
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.backup_service import BackupService
from app.services.condominium_service import CondominiumService
from app.services.dashboard_service import DashboardService
from app.services.export_service import ExportService
from app.services.import_service import ImportService
from app.services.inspection_service import InspectionService
from app.services.unit_service import UnitService
from app.services.user_service import UserService
from app.session import SessionManager
from app.ui import theme
from app.ui.components import ActionButton, EmptyState, FloatingCard, SearchPanel, Sidebar, TopMetricCard
from app.ui.condominiums_view import CondominiumsDialog
from app.ui.dialogs import ask_yes_no, show_error, show_info
from app.ui.inspections_view import InspectionsDialog
from app.ui.irregularity_rules_view import IrregularityRulesDialog
from app.ui.toasts import show_toast
from app.ui.unit_detail import UnitDetailDialog
from app.ui.unit_form import UnitFormDialog
from app.ui.unit_table import UnitTable
from app.ui.users_view import UsersDialog
from app.utils.errors import ApiConnectionError, ApiTimeoutError, ApiUnauthorizedError, DesktopApiError

logger = logging.getLogger(__name__)


class CondoBaseApp(ctk.CTk):
    def __init__(self, session: SessionManager, api: ApiClient, auth_service: AuthService) -> None:
        super().__init__()
        theme.setup_theme()
        self.session = session
        self.api = api
        self.auth_service = auth_service
        self.condominium_service = CondominiumService(api)
        self.service = UnitService(api, self.condominium_service)
        self.dashboard_service = DashboardService(api)
        self.user_service = UserService(api)
        self.import_service = ImportService(api)
        self.export_service = ExportService(api)
        self.backup_service = BackupService(api)
        self.inspection_service = InspectionService(api)
        self.audit_service = AuditService(api)
        self.current_units: list[Unit] = []
        self.all_units: list[Unit] = []
        self.logged_out = False

        self.title(APP_NAME)
        icon_path = resource_path("assets", "app_icon.ico")
        if icon_path.exists():
            self.iconbitmap(icon_path)
        self.geometry("1320x800")
        self.minsize(1180, 720)
        self.configure(fg_color=theme.BG)

        self.search_var = ctk.StringVar()
        self.condominium_var = ctk.StringVar(value="Todos")
        self.status_var = ctk.StringVar(value="Todos")
        self.footer_var = ctk.StringVar(value="")

        self.metric_cards: dict[str, TopMetricCard] = {}
        self.selection_buttons: list[ctk.CTkButton] = []
        self.write_buttons: list[ctk.CTkButton] = []

        self._build_layout()
        self.refresh_filters()
        self.refresh_table()
        logger.info("Interface desktop conectada iniciada")

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=theme.SIDEBAR_WIDTH + theme.PAGE_PAD)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = Sidebar(
            self,
            actions={
                "condominiums": self.open_condominiums if self.session.can_write() else None,
                "inspections": self.open_inspections if self.session.can("inspections.view") else None,
                "irregularity_rules": (
                    self.open_irregularity_rules if self.session.can("irregularity_rules.manage") else None
                ),
                "users": self.open_users if self.session.can_manage_users() else None,
                "import": self.import_excel if self.session.can_import() else None,
                "export": self.export_data if self.session.can_export() else None,
                "backup": self.backup_database if self.session.can_backup() else None,
            },
        )
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(theme.PAGE_PAD, 0), pady=theme.PAGE_PAD)

        main = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew", padx=theme.PAGE_PAD, pady=theme.PAGE_PAD)
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(3, weight=1)

        self._build_topbar(main).grid(row=0, column=0, sticky="ew", pady=(0, 14))

        self.search_panel = SearchPanel(
            main,
            self.search_var,
            self.condominium_var,
            self.status_var,
            self.refresh_table,
            self.clear_search,
            ["Todos", *STATUS_OPTIONS],
        )
        self.search_panel.grid(row=1, column=0, sticky="ew", pady=(0, 14))

        self._build_action_bar(main).grid(row=2, column=0, sticky="ew", pady=(0, 10))

        self.table_area = ctk.CTkFrame(main, fg_color=theme.BG)
        self.table_area.grid(row=3, column=0, sticky="nsew", pady=(0, 10))
        self.table_area.grid_columnconfigure(0, weight=1)
        self.table_area.grid_rowconfigure(0, weight=1)

        self.table = UnitTable(self.table_area)
        self.table.grid(row=0, column=0, sticky="nsew")
        self.table.bind_double_click(self._double_click_selected)
        self.table.bind_selection(self._update_selection_state)
        self.table.bind_context_menu(
            self.show_details,
            self.open_edit_dialog if self.session.can_write() else None,
            self.deactivate_selected if self.session.can_write() else None,
        )

        self.empty_state = EmptyState(
            self.table_area,
            "Nenhuma unidade encontrada",
            "Cadastre uma unidade no servidor CondoBase ou ajuste os filtros de busca.",
            "Nova unidade",
            self.open_new_dialog,
            "Limpar busca",
            self.clear_search,
        )
        self.empty_state.grid(row=0, column=0, sticky="nsew")
        self.empty_state.grid_remove()

        footer = ctk.CTkFrame(main, fg_color=theme.BG)
        footer.grid(row=4, column=0, sticky="ew")
        footer.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(footer, textvariable=self.footer_var, text_color=theme.SUBTLE, font=theme.font(11)).grid(
            row=0, column=0, sticky="w"
        )

    def _build_topbar(self, master) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(master, fg_color=theme.BG)
        frame.grid_columnconfigure(0, weight=1)

        user = self.session.user
        ctk.CTkLabel(
            frame,
            text="Unidades",
            font=theme.title_font(24, "bold"),
            text_color=theme.TEXT,
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            frame,
            text=f"{user.name if user else 'Usuário'} / {user.role if user else 'consulta'} / {self.session.api_base_url}",
            font=theme.font(12),
            text_color=theme.MUTED,
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        metrics = ctk.CTkFrame(frame, fg_color=theme.BG)
        metrics.grid(row=0, column=1, rowspan=2, sticky="e")
        metric_specs = [
            ("total_unidades", "Total", theme.TEXT),
            ("ativas", "Ativas", theme.SUCCESS),
            ("alugadas", "Alugadas", theme.ACCENT),
            ("vazias", "Vazias", theme.GRAY),
            ("reservadas", "Reservadas", theme.WARNING),
            ("em_obra", "Em obra", theme.ORANGE),
            ("em_revisao", "Em revisao", theme.PURPLE),
        ]
        for column, (key, label, color) in enumerate(metric_specs):
            card = TopMetricCard(metrics, label, color)
            card.grid(row=0, column=column, padx=(0 if column == 0 else 8, 0), sticky="ew")
            self.metric_cards[key] = card

        ActionButton(metrics, "Sair", self.logout, "danger").grid(row=0, column=len(metric_specs), padx=(12, 0))
        return frame

    def _build_action_bar(self, master) -> ctk.CTkFrame:
        frame = FloatingCard(master, glass=True, tint=theme.ACCENT, corner_radius=theme.RADIUS)
        frame.grid_columnconfigure(9, weight=1)

        new_button = ActionButton(frame, "Nova unidade", self.open_new_dialog, "primary")
        new_button.grid(row=0, column=0, padx=(12, 6), pady=10)
        edit_button = ActionButton(frame, "Editar", self.open_edit_dialog)
        edit_button.grid(row=0, column=1, padx=6, pady=10)
        details_button = ActionButton(frame, "Visualizar", self.show_details)
        details_button.grid(row=0, column=2, padx=6, pady=10)
        deactivate_button = ActionButton(frame, "Desativar", self.deactivate_selected, "danger")
        deactivate_button.grid(row=0, column=3, sticky="w", padx=6, pady=10)

        condominiums_button = ActionButton(frame, "Condominios", self.open_condominiums)
        condominiums_button.grid(row=0, column=4, padx=6, pady=10)
        users_button = ActionButton(frame, "Usuarios", self.open_users)
        users_button.grid(row=0, column=5, padx=6, pady=10)
        import_button = ActionButton(frame, "Importar Excel", self.import_excel)
        import_button.grid(row=0, column=6, padx=6, pady=10)
        export_button = ActionButton(frame, "Exportar", self.export_data, "success")
        export_button.grid(row=0, column=7, padx=6, pady=10)
        backup_button = ActionButton(frame, "Backup", self.backup_database, "purple")
        backup_button.grid(row=0, column=8, padx=(6, 12), pady=10)

        self.selection_buttons = [edit_button, details_button, deactivate_button]
        self.write_buttons = [new_button, edit_button, deactivate_button]
        if not self.session.can_write():
            for button in self.write_buttons:
                button.configure(state="disabled")
            condominiums_button.configure(state="disabled")
        if not self.session.can_manage_users():
            users_button.configure(state="disabled")
        if not self.session.can_import():
            import_button.configure(state="disabled")
        if not self.session.can_export():
            export_button.configure(state="disabled")
        if not self.session.can_backup():
            backup_button.configure(state="disabled")
        return frame

    def refresh_filters(self) -> None:
        try:
            condominiums = ["Todos", *self.service.list_condominiums()]
        except DesktopApiError as exc:
            self._handle_api_error(exc, "Erro inesperado ao carregar condomínios.")
            return
        self.search_panel.set_condominiums(condominiums)
        if self.condominium_var.get() not in condominiums:
            self.condominium_var.set("Todos")
        self.search_panel.refresh_chips()

    def refresh_table(self) -> None:
        condominium = self._selected_filter(self.condominium_var.get())
        status = self._selected_filter(self.status_var.get())
        try:
            self.all_units = self.service.list_units({"limit": 500})
            if self.search_var.get().strip() or condominium or status:
                self.current_units = self.service.search_units(
                    term=self.search_var.get(),
                    condominium=condominium,
                    status=status,
                )
            else:
                self.current_units = self.all_units
            self._update_metrics()
        except DesktopApiError as exc:
            self._handle_api_error(exc, "Erro inesperado ao carregar unidades.")
            return

        self.table.set_units(self.current_units)
        self.search_panel.refresh_chips()
        self._update_empty_state()
        self._update_selection_state()

        total = len(self.current_units)
        self.footer_var.set(
            f"{total} unidade{'s' if total != 1 else ''} exibida{'s' if total != 1 else ''}  /  {APP_SUBTITLE}"
        )

    def clear_search(self) -> None:
        self.search_var.set("")
        self.condominium_var.set("Todos")
        self.status_var.set("Todos")
        self.refresh_table()

    def open_new_dialog(self) -> None:
        if not self._can_write_or_warn():
            return
        UnitFormDialog(self, self.service, self._after_save)

    def open_edit_dialog(self) -> None:
        if not self._can_write_or_warn():
            return
        unit = self._selected_or_warn()
        if not unit:
            return
        try:
            fresh = self.service.get_unit(unit.id or 0)
        except DesktopApiError as exc:
            self._handle_api_error(exc, "Erro inesperado ao carregar unidade.")
            return
        UnitFormDialog(self, self.service, self._after_save, fresh)

    def show_details(self) -> None:
        unit = self._selected_or_warn()
        if not unit:
            return
        try:
            fresh = self.service.get_unit(unit.id or 0)
        except DesktopApiError as exc:
            self._handle_api_error(exc, "Erro inesperado ao carregar unidade.")
            return
        UnitDetailDialog(
            self,
            fresh,
            self.open_edit_dialog if self.session.can_write() else None,
            self.inspection_service,
            self.audit_service,
            self.session,
        )

    def deactivate_selected(self) -> None:
        if not self._can_write_or_warn():
            return
        unit = self._selected_or_warn()
        if not unit:
            return

        confirmed = ask_yes_no(
            "Desativar unidade",
            "Deseja realmente desativar esta unidade? Ela não será apagada definitivamente.",
        )
        if not confirmed:
            return

        try:
            self.service.deactivate_unit(unit.id or 0)
        except DesktopApiError as exc:
            self._handle_api_error(exc, "Não foi possível desativar a unidade.")
            return

        show_info("CondoBase", "Unidade marcada como inativa.")
        self._after_save()

    def import_excel(self) -> None:
        if not self.session.can_import():
            show_error("Permissao", "Voce nao tem permissao para importar dados.")
            return
        filename = filedialog.askopenfilename(
            title="Selecionar planilha de unidades",
            filetypes=[("Planilhas Excel", "*.xlsx"), ("Todos os arquivos", "*.*")],
        )
        if not filename:
            return
        update_existing = ask_yes_no(
            "Importar Excel",
            "Atualizar unidades existentes quando encontrar condominio, quadra e lote iguais?",
        )
        try:
            report = self.import_service.import_excel(Path(filename), update_existing=update_existing)
        except DesktopApiError as exc:
            self._handle_api_error(exc, "Nao foi possivel importar a planilha.")
            return
        message = (
            f"Lidas: {report.get('total_rows', 0)}\n"
            f"Importadas: {report.get('created', 0)}\n"
            f"Atualizadas: {report.get('updated', 0)}\n"
            f"Ignoradas: {report.get('skipped', 0)}"
        )
        errors = report.get("errors") or []
        if errors:
            message += f"\nErros: {len(errors)}"
        show_info("Relatorio de importacao", message)
        show_toast(self, "Importacao concluida", "Tabela atualizada com dados do servidor.", "success")
        logger.info("Importacao Excel concluida: %s", report)
        self._after_save()

    def export_data(self) -> None:
        if not self.session.can_export():
            show_error("Permissao", "Voce nao tem permissao para exportar dados.")
            return
        export_excel = ask_yes_no("Exportar", "Deseja exportar em Excel? Escolha Nao para CSV.")
        default_name = "condobase_unidades.xlsx" if export_excel else "condobase_unidades.csv"
        extension = ".xlsx" if export_excel else ".csv"
        filename = filedialog.asksaveasfilename(
            title="Salvar exportacao",
            initialdir=str(EXPORTS_DIR),
            initialfile=default_name,
            defaultextension=extension,
            filetypes=[("Excel", "*.xlsx")] if export_excel else [("CSV", "*.csv")],
        )
        if not filename:
            return
        try:
            saved = (
                self.export_service.export_excel(Path(filename))
                if export_excel
                else self.export_service.export_csv(Path(filename))
            )
        except DesktopApiError as exc:
            self._handle_api_error(exc, "Nao foi possivel exportar os dados.")
            return
        show_toast(self, "Exportacao concluida", str(saved), "success")
        logger.info("Exportacao salva em %s", saved)

    def backup_database(self) -> None:
        if not self.session.can_backup():
            show_error("Permissao", "Apenas administradores podem gerar backup.")
            return
        try:
            backup = self.backup_service.create_backup()
            filename = backup.get("filename")
            if filename:
                destination = BACKUPS_DIR / filename
                self.backup_service.download_backup(filename, destination)
                show_toast(self, "Backup criado", str(destination), "success")
            else:
                show_info("Backup", "Backup criado no servidor.")
        except DesktopApiError as exc:
            self._handle_api_error(exc, "Nao foi possivel criar backup.")
            return
        logger.info("Backup solicitado via API")

    def open_condominiums(self) -> None:
        if not self.session.can_write():
            show_error("Permissao", "Voce nao tem permissao para gerenciar condominios.")
            return
        CondominiumsDialog(self, self.condominium_service, on_changed=self._after_save)

    def open_inspections(self) -> None:
        if not self.session.can("inspections.view"):
            show_error("Permissao", "Voce nao tem permissao para ver fiscalizacoes.")
            return
        InspectionsDialog(self, self.inspection_service, self.service, self.session)

    def open_irregularity_rules(self) -> None:
        if not self.session.can("irregularity_rules.manage"):
            show_error("Permissao", "Voce nao tem permissao para gerenciar o catalogo de irregularidades.")
            return
        IrregularityRulesDialog(self, self.inspection_service)

    def open_users(self) -> None:
        if not self.session.can_manage_users():
            show_error("Permissao", "Apenas administradores podem gerenciar usuarios.")
            return
        UsersDialog(self, self.user_service)

    def logout(self) -> None:
        self.auth_service.logout()
        self.logged_out = True
        self.destroy()

    def _after_save(self) -> None:
        self.refresh_filters()
        self.refresh_table()

    def _selected_or_warn(self) -> Unit | None:
        unit = self.table.selected_unit()
        if unit is None:
            show_error("Seleção", "Selecione uma unidade na tabela.")
        return unit

    def _double_click_selected(self) -> None:
        if self.session.can_write():
            self.open_edit_dialog()
        else:
            self.show_details()

    def _update_metrics(self) -> None:
        try:
            summary = self.dashboard_service.get_summary()
        except DesktopApiError:
            summary = {
                "total_unidades": len(self.all_units),
                "ativas": len([unit for unit in self.all_units if unit.status == "ativo"]),
                "em_obra": len([unit for unit in self.all_units if unit.status == "em obra"]),
                "em_revisao": len([unit for unit in self.all_units if unit.status == "em revisão"]),
            }
        for key, card in self.metric_cards.items():
            card.set_value(int(summary.get(key, 0)))

    def _update_empty_state(self) -> None:
        if self.current_units:
            self.empty_state.grid_remove()
            self.table.grid()
            return

        self.table.grid_remove()
        self.empty_state.grid(row=0, column=0, sticky="nsew")

    def _update_selection_state(self) -> None:
        selected = self.table.selected_unit() is not None
        can_write = self.session.can_write()
        for index, button in enumerate(self.selection_buttons):
            if index == 1:
                button.configure(state="normal" if selected else "disabled")
            else:
                button.configure(state="normal" if selected and can_write else "disabled")

    def _can_write_or_warn(self) -> bool:
        if self.session.can_write():
            return True
        show_error("Permissão", "Você não tem permissão para executar esta ação.")
        return False

    def _handle_api_error(self, exc: DesktopApiError, fallback: str) -> None:
        logger.exception("Erro de API no desktop")
        if isinstance(exc, ApiUnauthorizedError):
            show_error("Sessão expirada", "Sessão expirada. Faça login novamente.")
            self.logged_out = True
            self.destroy()
            return
        if isinstance(exc, (ApiConnectionError, ApiTimeoutError)):
            show_error("Servidor CondoBase", exc.message)
            return
        show_error("CondoBase", exc.message or fallback)

    @staticmethod
    def _selected_filter(value: str) -> str | None:
        return None if value == "Todos" else value
