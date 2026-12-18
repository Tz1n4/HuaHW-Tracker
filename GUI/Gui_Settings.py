#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI_Settings.py — Settings dialog for UniHW-Parser.
Вид: слева список разделов, справа содержимое.
Страница Self-test показывает результат прямо в окне.
Секция CRM2: только токен (Bearer).
Диагностика: логи (автоочистка, хранить N дней, открыть/очистить каталог).
"""

import os
import sys
import subprocess

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QGroupBox, QRadioButton, QCheckBox, QLineEdit,
    QPushButton, QLabel, QButtonGroup, QFileDialog,
    QMessageBox, QComboBox, QFormLayout, QApplication,
    QListWidget, QStackedWidget, QWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

from Utils.Utils_Locale import (
    tr, trf,
    set_language, get_language,
    AVAILABLE_LANGUAGES, DEFAULT_LANGUAGE,
)
from Utils.Utils_Settings import (
    read_crm_enabled, write_crm_enabled,
    read_crm_token, write_crm_token,
    read_log_cleanup_enabled, write_log_cleanup_enabled,
    read_log_cleanup_days, write_log_cleanup_days,
)


DEFAULTS = {
    "start_mode":        "last",
    "default_folder":    "",
    "export_folder":     "",
    "always_ask_export": True,
    "auto_open":         False,
    "auto_open_details": False,
    "include_synthetic": False,
    "ask_customer":      True,
    "clear_console":     True,
    "clear_table":       True,
    "verbose_logging":   False,
    "language":          DEFAULT_LANGUAGE,
    "detailed_components": "Controller,Disk,Power Supply,BBU,Fan,I/O Module,Expansion Board,SFP Module,Enclosure",
    "log_cleanup_enabled": False,
    "log_cleanup_days":    0,
}


class SettingsDialog(QDialog):
    """Settings dialog. Reads/writes via the passed QSettings instance."""

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings

        self.setWindowTitle(tr("settings_title"))
        self.setMinimumSize(720, 560)

        self._lang_at_open = self.settings.value(
            "General/language", DEFAULTS["language"], type=str
        )

        self._build_ui()
        self._load_from_settings()

    # --------------------------------------------------------------------------
    # UI
    # --------------------------------------------------------------------------

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(12)

        body = QHBoxLayout()
        body.setSpacing(12)

        # --- Левое меню разделов ---
        self.nav_list = QListWidget()
        self.nav_list.setFixedWidth(180)
        self.nav_list.setStyleSheet("""
            QListWidget {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #3c3c3c;
                border-radius: 3px;
                outline: none;
            }
            QListWidget::item {
                padding: 8px 10px;
            }
            QListWidget::item:selected {
                background-color: #2d2d2d;
                color: #2196F3;
                font-weight: bold;
            }
            QListWidget::item:hover {
                background-color: #2a2a2a;
            }
        """)
        self.nav_list.addItem(tr("settings_general"))
        self.nav_list.addItem(tr("settings_output"))
        self.nav_list.addItem(tr("settings_diagnostics"))
        self.nav_list.addItem(tr("crm_box"))
        self.nav_list.addItem(tr("settings_selftest"))

        body.addWidget(self.nav_list)

        # --- Правая часть: страницы ---
        self.stack = QStackedWidget()

        self.stack.addWidget(self._build_page_general())
        self.stack.addWidget(self._build_page_output())
        self.stack.addWidget(self._build_page_diagnostics())
        self.stack.addWidget(self._build_page_crm())
        self.stack.addWidget(self._build_page_selftest())

        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)

        self.nav_list.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav_list.setCurrentRow(0)

        # --- Нижние кнопки ---
        btn_row = QHBoxLayout()

        self.reset_btn = QPushButton(tr("settings_reset"))
        self.reset_btn.setStyleSheet(self._btn_style_dark())
        self.reset_btn.clicked.connect(self._reset_to_defaults)
        btn_row.addWidget(self.reset_btn)

        btn_row.addStretch(1)

        cancel_btn = QPushButton(tr("cancel"))
        cancel_btn.setStyleSheet(self._btn_style_dark())
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_btn = QPushButton(tr("save"))
        save_btn.setStyleSheet(self._btn_style_primary())
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._save_and_close)
        btn_row.addWidget(save_btn)

        root.addLayout(btn_row)

    def _build_page_general(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        mode_label = QLabel(tr("settings_start_mode"))
        mode_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(mode_label)

        self.mode_group = QButtonGroup(self)
        self.rb_single = QRadioButton(tr("settings_rb_single"))
        self.rb_batch  = QRadioButton(tr("settings_rb_batch"))
        self.rb_last   = QRadioButton(tr("settings_rb_last"))
        self.mode_group.addButton(self.rb_single)
        self.mode_group.addButton(self.rb_batch)
        self.mode_group.addButton(self.rb_last)

        layout.addWidget(self.rb_single)
        layout.addWidget(self.rb_batch)
        layout.addWidget(self.rb_last)

        layout.addSpacing(8)

        folder_label = QLabel(tr("settings_default_folder"))
        folder_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(folder_label)

        folder_row = QHBoxLayout()
        self.folder_edit = QLineEdit()
        self.folder_edit.setPlaceholderText(tr("settings_default_folder_ph"))
        folder_row.addWidget(self.folder_edit, 1)

        browse_btn = QPushButton(tr("browse"))
        browse_btn.clicked.connect(self._browse_folder)
        folder_row.addWidget(browse_btn)

        layout.addLayout(folder_row)

        layout.addSpacing(8)

        export_label = QLabel(tr("settings_export_folder"))
        export_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(export_label)

        export_row = QHBoxLayout()
        self.export_edit = QLineEdit()
        self.export_edit.setPlaceholderText(tr("settings_default_folder_ph"))
        export_row.addWidget(self.export_edit, 1)

        export_browse_btn = QPushButton(tr("browse"))
        export_browse_btn.clicked.connect(self._browse_export_folder)
        export_row.addWidget(export_browse_btn)

        layout.addLayout(export_row)

        self.cb_always_ask_export = QCheckBox(tr("settings_always_ask_export"))
        layout.addWidget(self.cb_always_ask_export)

        layout.addSpacing(8)

        lang_label = QLabel(tr("settings_language"))
        lang_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(lang_label)

        self.lang_combo = QComboBox()
        for code, name in AVAILABLE_LANGUAGES.items():
            self.lang_combo.addItem(name, code)
        layout.addWidget(self.lang_combo)

        layout.addStretch(1)
        return page

    def _build_page_output(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        self.cb_auto_open = QCheckBox(tr("settings_auto_open"))
        layout.addWidget(self.cb_auto_open)

        self.cb_auto_open_details = QCheckBox(tr("settings_auto_open_details"))
        layout.addWidget(self.cb_auto_open_details)

        self.cb_synthetic = QCheckBox(tr("settings_include_synthetic"))
        layout.addWidget(self.cb_synthetic)

        self.cb_ask_customer = QCheckBox(tr("settings_ask_customer"))
        layout.addWidget(self.cb_ask_customer)

        layout.addStretch(1)
        return page

    def _build_page_diagnostics(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        self.cb_clear_console = QCheckBox(tr("settings_clear_console"))
        layout.addWidget(self.cb_clear_console)

        self.cb_clear_table = QCheckBox(tr("settings_clear_table"))
        layout.addWidget(self.cb_clear_table)

        self.cb_verbose = QCheckBox(tr("settings_verbose"))
        layout.addWidget(self.cb_verbose)

        layout.addSpacing(8)

        # --- Логи: автоочистка + дни ---
        self.cb_log_cleanup = QCheckBox(tr("settings_log_cleanup"))
        layout.addWidget(self.cb_log_cleanup)

        days_row = QHBoxLayout()
        self.log_cleanup_days_edit = QLineEdit()
        self.log_cleanup_days_edit.setFixedWidth(80)
        self.log_cleanup_days_edit.setPlaceholderText("0")
        days_row.addWidget(self.log_cleanup_days_edit)

        days_hint = QLabel(tr("settings_log_cleanup_days_hint"))
        days_hint.setStyleSheet("color: #888;")
        days_row.addWidget(days_hint, 1)
        layout.addLayout(days_row)

        # --- Кнопки: открыть / очистить каталог логов ---
        log_btns_row = QHBoxLayout()

        self.open_logs_btn = QPushButton(tr("settings_open_logs"))
        self.open_logs_btn.setStyleSheet(self._btn_style_dark())
        self.open_logs_btn.clicked.connect(self._open_logs_folder)
        log_btns_row.addWidget(self.open_logs_btn)

        self.clear_logs_btn = QPushButton(tr("settings_clear_logs"))
        self.clear_logs_btn.setStyleSheet(self._btn_style_dark())
        self.clear_logs_btn.clicked.connect(self._clear_logs_folder)
        log_btns_row.addWidget(self.clear_logs_btn)

        log_btns_row.addStretch(1)
        layout.addLayout(log_btns_row)

        layout.addStretch(1)
        return page

    def _build_page_crm(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        self.cb_crm_enabled = QCheckBox(tr("crm_enabled"))
        layout.addWidget(self.cb_crm_enabled)

        crm_form = QFormLayout()
        crm_form.setSpacing(8)

        self.crm_token_edit = QLineEdit()
        self.crm_token_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.crm_token_edit.setPlaceholderText(tr("crm_ph_token"))
        crm_form.addRow(tr("crm_label_token"), self.crm_token_edit)

        layout.addLayout(crm_form)

        crm_btn_row = QHBoxLayout()
        self.crm_test_btn = QPushButton(tr("crm_btn_test"))
        self.crm_test_btn.clicked.connect(self._test_crm)
        crm_btn_row.addWidget(self.crm_test_btn)
        crm_btn_row.addStretch(1)
        layout.addLayout(crm_btn_row)

        self.crm_test_label = QLabel("")
        self.crm_test_label.setWordWrap(True)
        self.crm_test_label.setStyleSheet("color: #aaa;")
        layout.addWidget(self.crm_test_label)

        layout.addStretch(1)
        return page

    def _build_page_selftest(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        hint = QLabel(tr("selftest_run_hint"))
        hint.setStyleSheet("color: #888;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        btn_row = QHBoxLayout()
        self.selftest_run_btn = QPushButton(tr("selftest_run_btn"))
        self.selftest_run_btn.clicked.connect(self._run_selftest)
        btn_row.addWidget(self.selftest_run_btn)
        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        self.selftest_summary = QLabel("")
        self.selftest_summary.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(self.selftest_summary)

        self.selftest_table = QTableWidget()
        self.selftest_table.setColumnCount(3)
        self.selftest_table.setHorizontalHeaderLabels([
            tr("selftest_col_param"),
            tr("selftest_col_status"),
            tr("selftest_col_value"),
        ])
        self.selftest_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.selftest_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.selftest_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.selftest_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.selftest_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.selftest_table.setAlternatingRowColors(True)
        self.selftest_table.verticalHeader().setVisible(False)
        self.selftest_table.setColumnWidth(0, 250)
        self.selftest_table.setStyleSheet("""
            QTableWidget {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #3c3c3c;
            }
            QHeaderView::section {
                background-color: #2d2d2d;
                color: #d4d4d4;
                border: 1px solid #3c3c3c;
                padding: 4px;
            }
        """)
        layout.addWidget(self.selftest_table, 1)

        return page

    # --------------------------------------------------------------------------
    # КНОПОЧНЫЕ СТИЛИ
    # --------------------------------------------------------------------------

    def _btn_style_dark(self):
        return """
            QPushButton {
                background-color: #2d2d2d; color: #d4d4d4;
                border: 1px solid #555555; border-radius: 5px;
                padding: 8px 15px;
            }
            QPushButton:hover { background-color: #3d3d3d; }
        """

    def _btn_style_primary(self):
        return """
            QPushButton {
                background-color: #2196F3; color: #FFFFFF;
                border: 1px solid #2196F3; border-radius: 5px;
                padding: 8px 16px; font-weight: bold;
            }
            QPushButton:hover { background-color: #1976D2; }
            QPushButton:disabled {
                background-color: #1e1e1e; color: #666666;
                border: 1px solid #333333;
            }
        """

    # --------------------------------------------------------------------------
    # LOAD / SAVE
    # --------------------------------------------------------------------------

    def _load_from_settings(self):
        s = self.settings

        start_mode = s.value("General/start_mode", DEFAULTS["start_mode"], type=str)
        if start_mode == "single":
            self.rb_single.setChecked(True)
        elif start_mode == "batch":
            self.rb_batch.setChecked(True)
        else:
            self.rb_last.setChecked(True)

        self.folder_edit.setText(
            s.value("General/default_folder", DEFAULTS["default_folder"], type=str)
        )
        self.export_edit.setText(
            s.value("General/export_folder", DEFAULTS["export_folder"], type=str)
        )

        self.cb_always_ask_export.setChecked(
            s.value("General/always_ask_export", DEFAULTS["always_ask_export"], type=bool)
        )
        self.cb_auto_open.setChecked(
            s.value("General/auto_open", DEFAULTS["auto_open"], type=bool)
        )
        self.cb_auto_open_details.setChecked(
            s.value("General/auto_open_details", DEFAULTS["auto_open_details"], type=bool)
        )
        self.cb_synthetic.setChecked(
            s.value("General/include_synthetic", DEFAULTS["include_synthetic"], type=bool)
        )
        self.cb_ask_customer.setChecked(
            s.value("General/ask_customer", DEFAULTS["ask_customer"], type=bool)
        )
        self.cb_clear_console.setChecked(
            s.value("General/clear_console", DEFAULTS["clear_console"], type=bool)
        )
        self.cb_clear_table.setChecked(
            s.value("General/clear_table", DEFAULTS["clear_table"], type=bool)
        )
        self.cb_verbose.setChecked(
            s.value("General/verbose_logging", DEFAULTS["verbose_logging"], type=bool)
        )

        cur_lang = s.value("General/language", DEFAULTS["language"], type=str)
        idx = self.lang_combo.findData(cur_lang)
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)

        self.cb_crm_enabled.setChecked(read_crm_enabled())
        self.crm_token_edit.setText(read_crm_token())

        self.cb_log_cleanup.setChecked(read_log_cleanup_enabled())
        self.log_cleanup_days_edit.setText(str(read_log_cleanup_days()))

    def _save_and_close(self):
        s = self.settings

        if self.rb_single.isChecked():
            s.setValue("General/start_mode", "single")
        elif self.rb_batch.isChecked():
            s.setValue("General/start_mode", "batch")
        else:
            s.setValue("General/start_mode", "last")

        s.setValue("General/default_folder", self.folder_edit.text().strip())
        s.setValue("General/export_folder", self.export_edit.text().strip())
        s.setValue("General/always_ask_export", self.cb_always_ask_export.isChecked())

        s.setValue("General/auto_open", self.cb_auto_open.isChecked())
        s.setValue("General/auto_open_details", self.cb_auto_open_details.isChecked())
        s.setValue("General/include_synthetic", self.cb_synthetic.isChecked())
        s.setValue("General/ask_customer", self.cb_ask_customer.isChecked())
        s.setValue("General/clear_console", self.cb_clear_console.isChecked())
        s.setValue("General/clear_table", self.cb_clear_table.isChecked())
        s.setValue("General/verbose_logging", self.cb_verbose.isChecked())

        new_lang = self.lang_combo.currentData() or DEFAULTS["language"]
        s.setValue("General/language", new_lang)

        s.sync()

        write_crm_enabled(self.cb_crm_enabled.isChecked())
        write_crm_token(self.crm_token_edit.text().strip())

        write_log_cleanup_enabled(self.cb_log_cleanup.isChecked())
        try:
            days = int(self.log_cleanup_days_edit.text().strip() or "0")
            if days < 0:
                days = 0
        except Exception:
            days = 0
        write_log_cleanup_days(days)

        if new_lang != self._lang_at_open:
            self._offer_restart(new_lang)

        self.accept()

    # --------------------------------------------------------------------------
    # ACTIONS
    # --------------------------------------------------------------------------

    def _browse_folder(self):
        current = self.folder_edit.text().strip()
        if not current or not os.path.isdir(current):
            current = ""

        folder = QFileDialog.getExistingDirectory(
            self, tr("settings_select_default_folder"), current
        )
        if folder:
            self.folder_edit.setText(folder)

    def _browse_export_folder(self):
        current = self.export_edit.text().strip()
        if not current or not os.path.isdir(current):
            current = ""

        folder = QFileDialog.getExistingDirectory(
            self, tr("settings_select_export_folder"), current
        )
        if folder:
            self.export_edit.setText(folder)

    def _reset_to_defaults(self):
        answer = QMessageBox.question(
            self, tr("settings_reset_title"),
            tr("settings_reset_text"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        if DEFAULTS["start_mode"] == "single":
            self.rb_single.setChecked(True)
        elif DEFAULTS["start_mode"] == "batch":
            self.rb_batch.setChecked(True)
        else:
            self.rb_last.setChecked(True)

        self.folder_edit.setText(DEFAULTS["default_folder"])
        self.export_edit.setText(DEFAULTS["export_folder"])
        self.cb_always_ask_export.setChecked(DEFAULTS["always_ask_export"])
        self.cb_auto_open.setChecked(DEFAULTS["auto_open"])
        self.cb_auto_open_details.setChecked(DEFAULTS["auto_open_details"])
        self.cb_synthetic.setChecked(DEFAULTS["include_synthetic"])
        self.cb_ask_customer.setChecked(DEFAULTS["ask_customer"])
        self.cb_clear_console.setChecked(DEFAULTS["clear_console"])
        self.cb_clear_table.setChecked(DEFAULTS["clear_table"])
        self.cb_verbose.setChecked(DEFAULTS["verbose_logging"])

        idx = self.lang_combo.findData(DEFAULTS["language"])
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)

        self.settings.setValue("General/detailed_components", DEFAULTS["detailed_components"])
        self.settings.sync()

        self.cb_crm_enabled.setChecked(False)
        self.crm_token_edit.setText("")

        self.cb_log_cleanup.setChecked(False)
        self.log_cleanup_days_edit.setText("0")

    # --------------------------------------------------------------------------
    # ЛОГИ: открыть / очистить каталог
    # --------------------------------------------------------------------------

    def _open_logs_folder(self):
        try:
            from Utils.Utils_Logger import open_logs_folder
            open_logs_folder()
        except Exception as e:
            QMessageBox.warning(self, tr("error"), str(e))

    def _clear_logs_folder(self):
        answer = QMessageBox.question(
            self, tr("settings_clear_logs_title"),
            tr("settings_clear_logs_text"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            from Utils.Utils_Logger import clear_logs_folder
            clear_logs_folder()
        except Exception as e:
            QMessageBox.warning(self, tr("error"), str(e))

    # --------------------------------------------------------------------------
    # CRM2 TEST
    # --------------------------------------------------------------------------

    def _test_crm(self):
        token = self.crm_token_edit.text().strip()

        if not token:
            self.crm_test_label.setStyleSheet("color: #F44336;")
            self.crm_test_label.setText(tr("crm_test_need_creds"))
            return

        self.crm_test_label.setStyleSheet("color: #aaa;")
        self.crm_test_label.setText(tr("crm_test_in_progress"))
        QApplication.processEvents()

        try:
            from Core.Core_CRM_Checker import CRMChecker
            checker = CRMChecker(token=token)
            ok, msg = checker.test_connection()
        except Exception as e:
            ok, msg = False, trf("crm_test_auth_failed", e=e)

        if ok:
            self.crm_test_label.setStyleSheet("color: #4CAF50;")
        else:
            self.crm_test_label.setStyleSheet("color: #F44336;")
        self.crm_test_label.setText(msg)

    # --------------------------------------------------------------------------
    # SELF-TEST (встроенный)
    # --------------------------------------------------------------------------

    def _run_selftest(self):
        try:
            from Utils.Utils_SelfTest import run_checks
        except Exception as e:
            QMessageBox.warning(self, tr("error"), f"Self-test module error: {e}")
            return

        test_file = None
        parent = self.parent()
        if parent and hasattr(parent, "path_edit"):
            p = parent.path_edit.text().strip()
            if p and os.path.isfile(p) and p.lower().endswith(".txt"):
                test_file = p

        try:
            results = run_checks(test_file=test_file)
        except Exception as e:
            results = [{"group": "Error", "subgroup": "", "label": str(e), "ok": False, "extra": ""}]

        ok_count = sum(1 for r in results if r["ok"])
        fail_count = len(results) - ok_count

        self.selftest_summary.setText(
            trf("selftest_result", ok=ok_count, fail=fail_count)
        )

        self.selftest_table.setRowCount(0)

        for r in results:
            row = self.selftest_table.rowCount()
            self.selftest_table.insertRow(row)

            label_item = QTableWidgetItem(r["label"])
            label_item.setForeground(QColor("#cccccc"))

            mark_item = QTableWidgetItem("✓" if r["ok"] else "✗")
            mark_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            mark_item.setForeground(QColor("#4CAF50") if r["ok"] else QColor("#F44336"))
            mark_item.setFont(QFont("Arial", 10, QFont.Weight.Bold))

            extra_item = QTableWidgetItem(r.get("extra", ""))
            extra_item.setForeground(QColor("#888888"))

            self.selftest_table.setItem(row, 0, label_item)
            self.selftest_table.setItem(row, 1, mark_item)
            self.selftest_table.setItem(row, 2, extra_item)

        self.selftest_table.resizeColumnsToContents()
        self.selftest_table.setColumnWidth(0, 250)

    # --------------------------------------------------------------------------
    # RESTART PROMPT
    # --------------------------------------------------------------------------

    def _offer_restart(self, new_lang):
        answer = QMessageBox.question(
            self,
            tr("settings_restart_title"),
            tr("settings_restart_text"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            if sys.platform == "win32":
                subprocess.Popen([sys.executable] + sys.argv)
                sys.exit(0)
            else:
                os.execv(sys.executable, [sys.executable] + sys.argv)
        except Exception as e:
            QMessageBox.warning(
                self, tr("error"),
                f"Failed to restart automatically: {e}\n\n"
                f"Please restart the application manually."
            )