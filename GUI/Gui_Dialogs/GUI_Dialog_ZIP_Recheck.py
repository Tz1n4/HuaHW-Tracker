#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI_Dialog_ZIP_Recheck.py — окно «Перерасчёт ЗИП по CRM2».
"""

import os

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFileDialog, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QProgressBar,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from Utils.Utils_Locale import tr, trf
from Utils.Utils_System import open_in_system, reveal_path
from Utils.Utils_Settings import read_crm_enabled, read_crm_user_login, read_crm_client_secret
from GUI.GUI_Workers import ZIPRecheckWorker


class ZIPRecheckDialog(QDialog):
    """Окно перерасчёта ЗИП-отчёта по CRM2."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("zip_recheck_title"))
        self.setMinimumSize(900, 620)

        self.file_path = ""
        self.last_output_path = ""
        self.worker = None
        self.checker = None

        self._build_ui()
        self._update_crm_indicator()

    # --------------------------------------------------------------------------
    # UI
    # --------------------------------------------------------------------------

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        header = QLabel(tr("zip_recheck_title"))
        header.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        layout.addWidget(header)

        hint = QLabel(tr("zip_recheck_hint"))
        hint.setStyleSheet("color: #888;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        # --- Индикатор CRM2 ---
        crm_row = QHBoxLayout()
        crm_label = QLabel(tr("zip_recheck_crm_label"))
        crm_label.setStyleSheet("color: #aaa; font-weight: bold;")
        crm_row.addWidget(crm_label)

        self.lbl_crm_status = QLabel("")
        crm_row.addWidget(self.lbl_crm_status)
        crm_row.addStretch(1)
        layout.addLayout(crm_row)

        # --- Выбор файла ---
        file_row = QHBoxLayout()
        file_label = QLabel(tr("zip_recheck_file_label"))
        file_label.setStyleSheet("color: #aaa; font-weight: bold;")
        file_row.addWidget(file_label)

        self.path_edit = QLineEdit()
        self.path_edit.setReadOnly(True)
        self.path_edit.setPlaceholderText(tr("zip_recheck_file_placeholder"))
        file_row.addWidget(self.path_edit, 1)

        self.browse_btn = QPushButton(tr("zip_recheck_browse"))
        self.browse_btn.clicked.connect(self._browse_file)
        file_row.addWidget(self.browse_btn)

        layout.addLayout(file_row)

        # --- Заказчик в CRM2 ---
        customer_row = QHBoxLayout()
        customer_label = QLabel(tr("zip_recheck_customer_label"))
        customer_label.setStyleSheet("color: #aaa; font-weight: bold;")
        customer_row.addWidget(customer_label)

        self.customer_value = QLabel("—")
        self.customer_value.setStyleSheet("color: #e0e0e0;")
        customer_row.addWidget(self.customer_value, 1)
        layout.addLayout(customer_row)

        # --- Таблица «Системы» ---
        self.systems_table = QTableWidget()
        self.systems_table.setColumnCount(5)
        self.systems_table.setHorizontalHeaderLabels([
            tr("col_sys_name"), tr("col_vendor"), tr("col_model"),
            tr("col_serial"), tr("col_components"),
        ])
        self.systems_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.systems_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.systems_table.setAlternatingRowColors(True)
        self.systems_table.setSortingEnabled(True)
        self.systems_table.verticalHeader().setVisible(False)

        header_view = self.systems_table.horizontalHeader()
        header_view.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header_view.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        header_view.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        header_view.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        header_view.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

        self.systems_table.setColumnWidth(0, 220)
        self.systems_table.setColumnWidth(1, 120)
        self.systems_table.setColumnWidth(2, 180)
        self.systems_table.setColumnWidth(3, 200)

        layout.addWidget(self.systems_table, 1)

        # --- Количество единиц оборудования ---
        self.units_label = QLabel("—")
        self.units_label.setStyleSheet("color: #aaa;")
        layout.addWidget(self.units_label)

        # --- Прогресс/статус ---
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #aaa;")
        layout.addWidget(self.status_label)

        # --- Нижние кнопки ---
        btn_row = QHBoxLayout()

        self.run_btn = QPushButton(tr("zip_recheck_run"))
        self.run_btn.setStyleSheet(self._btn_style_primary())
        self.run_btn.setEnabled(False)
        self.run_btn.clicked.connect(self._run_recheck)
        btn_row.addWidget(self.run_btn)

        self.open_btn = QPushButton(tr("zip_recheck_open_result"))
        self.open_btn.setStyleSheet(self._btn_style_dark())
        self.open_btn.setEnabled(False)
        self.open_btn.clicked.connect(self._open_result)
        btn_row.addWidget(self.open_btn)

        btn_row.addStretch(1)

        close_btn = QPushButton(tr("close"))
        close_btn.setStyleSheet(self._btn_style_dark())
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)

        layout.addLayout(btn_row)

    # --------------------------------------------------------------------------
    # CRM2
    # --------------------------------------------------------------------------

    def _update_crm_indicator(self):
        if not read_crm_enabled():
            self.lbl_crm_status.setStyleSheet("color: #F44336;")
            self.lbl_crm_status.setText(tr("zip_recheck_crm_disabled"))
            self.checker = None
            return

        try:
            from Core.Core_CRM_Checker import CRMChecker
            checker = CRMChecker(
                client_secret=read_crm_client_secret(),
                user_login=read_crm_user_login(),
            )
            if checker.check_connection():
                self.checker = checker
                self.lbl_crm_status.setStyleSheet("color: #4CAF50;")
                self.lbl_crm_status.setText(tr("zip_recheck_crm_available"))
            else:
                self.checker = None
                self.lbl_crm_status.setStyleSheet("color: #F44336;")
                self.lbl_crm_status.setText(tr("zip_recheck_crm_unavailable"))
        except Exception:
            self.checker = None
            self.lbl_crm_status.setStyleSheet("color: #F44336;")
            self.lbl_crm_status.setText(tr("zip_recheck_crm_unavailable"))

    # --------------------------------------------------------------------------
    # ВЫБОР ФАЙЛА
    # --------------------------------------------------------------------------

    def _browse_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, tr("zip_recheck_title"), "", "Excel Files (*.xlsx);;All Files (*)"
        )
        if not file_path:
            return

        self.file_path = file_path
        self.path_edit.setText(file_path)
        self._load_file_info()

    def _load_file_info(self):
        from Core.Core_Export_Excel.Core_Export_Excel_Recheck import inspect_zip_file

        result = inspect_zip_file(self.file_path)
        if not result.get("ok"):
            QMessageBox.warning(self, tr("zip_recheck_error"), result.get("error", ""))
            self.systems_table.setRowCount(0)
            self.units_label.setText("—")
            self.run_btn.setEnabled(False)
            return

        # Заказчик (из B2)
        cust = (result.get("customer") or "").strip()
        if not cust:
            cust = tr("zip_recheck_customer_not_specified")
        self.customer_value.setText(cust)

        systems = result.get("systems", [])

        self.systems_table.setSortingEnabled(False)
        self.systems_table.setRowCount(0)

        for sys_item in systems:
            row = self.systems_table.rowCount()
            self.systems_table.insertRow(row)

            self.systems_table.setItem(row, 0, QTableWidgetItem(str(sys_item.get("name", ""))))
            self.systems_table.setItem(row, 1, QTableWidgetItem(str(sys_item.get("vendor", ""))))
            self.systems_table.setItem(row, 2, QTableWidgetItem(str(sys_item.get("model", ""))))
            self.systems_table.setItem(row, 3, QTableWidgetItem(str(sys_item.get("serial", ""))))

            comp_item = QTableWidgetItem(str(sys_item.get("components", 0)))
            comp_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.systems_table.setItem(row, 4, comp_item)

        self.systems_table.setSortingEnabled(True)

        self.units_label.setText(trf("zip_recheck_units_label", n=len(systems)))

        self.run_btn.setEnabled(bool(systems))
        self.open_btn.setEnabled(False)
        self.last_output_path = ""

    # --------------------------------------------------------------------------
    # ЗАПУСК
    # --------------------------------------------------------------------------

    def _run_recheck(self):
        if not self.file_path:
            QMessageBox.warning(self, tr("zip_recheck_error"), tr("zip_recheck_no_file"))
            return

        # Проверка CRM2 при нажатии
        self._update_crm_indicator()
        if self.checker is None:
            QMessageBox.warning(self, tr("zip_recheck_error"), tr("zip_recheck_crm_required"))
            return

        self.run_btn.setEnabled(False)
        self.browse_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText(tr("zip_recheck_in_progress"))

        self.worker = ZIPRecheckWorker(self.file_path, self.checker)
        self.worker.log_signal.connect(self.status_label.setText)
        self.worker.progress_signal.connect(self._on_progress)
        self.worker.finished_signal.connect(self._on_finished)
        self.worker.start()

    def _on_progress(self, text, percent):
        self.progress_bar.setValue(percent)
        self.status_label.setText(text)

    def _on_finished(self, success, message, output_path):
        self.run_btn.setEnabled(True)
        self.browse_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        if success and output_path:
            self.last_output_path = output_path
            self.open_btn.setEnabled(True)
            self.status_label.setText(tr("zip_recheck_done"))
            QMessageBox.information(
                self, tr("zip_recheck_done_title"),
                trf("zip_recheck_done_text", path=output_path)
            )
        else:
            self.status_label.setText(message)
            QMessageBox.critical(self, tr("zip_recheck_error"), message)

    def _open_result(self):
        if not self.last_output_path or not os.path.exists(self.last_output_path):
            QMessageBox.warning(self, tr("zip_recheck_error"), tr("zip_recheck_no_result"))
            return

        if not reveal_path(self.last_output_path):
            open_in_system(os.path.dirname(self.last_output_path))

    # --------------------------------------------------------------------------
    # СТИЛИ
    # --------------------------------------------------------------------------

    def _btn_style_dark(self):
        return """
            QPushButton {
                background-color: #2d2d2d; color: #d4d4d4;
                border: 1px solid #555555; border-radius: 5px;
                padding: 8px 15px;
            }
            QPushButton:hover { background-color: #3d3d3d; }
            QPushButton:disabled {
                background-color: #1e1e1e; color: #666666;
                border: 1px solid #333333;
            }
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