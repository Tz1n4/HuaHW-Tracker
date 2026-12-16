#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI_Dialog_Detailed_Analysis.py — окна для детального анализа оборудования.
"""

import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QGroupBox, QMessageBox, 
    QTabWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from Utils.Utils_Locale import tr, trf
from Utils.Utils_System import open_in_system

from GUI.GUI_Vendors_Details_Tabs.GUI_Vendors_Details_Registry import (
    DETAILS_TABS, ALL_COMPONENTS
)
from Core.Core_System_Info import parse_system_info


class ComponentSelectionDialog(QDialog):
    """Окно со списком компонентов и галочками."""

    def __init__(self, current_selected, all_components, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("da_select_title"))
        self.setMinimumSize(350, 400)

        self.current_selected = set(current_selected)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        lbl = QLabel(tr("da_select_label"))
        lbl.setStyleSheet("color: #aaa;")
        layout.addWidget(lbl)

        select_btn_layout = QHBoxLayout()
        
        btn_select_all = QPushButton(tr("da_select_all"))
        btn_select_all.setStyleSheet(self._btn_style_small())
        btn_select_all.clicked.connect(lambda: self._toggle_all(True))
        select_btn_layout.addWidget(btn_select_all)

        btn_deselect_all = QPushButton(tr("da_deselect_all"))
        btn_deselect_all.setStyleSheet(self._btn_style_small())
        btn_deselect_all.clicked.connect(lambda: self._toggle_all(False))
        select_btn_layout.addWidget(btn_deselect_all)
        
        select_btn_layout.addStretch(1)
        layout.addLayout(select_btn_layout)

        self.components_list = QListWidget()
        self.components_list.setStyleSheet("""
            QListWidget {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #3c3c3c;
                border-radius: 3px;
            }
            QListWidget::item { padding: 4px; }
        """)
        
        for comp in all_components:
            item = QListWidgetItem(comp)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            if comp in self.current_selected:
                item.setCheckState(Qt.CheckState.Checked)
            else:
                item.setCheckState(Qt.CheckState.Unchecked)
            self.components_list.addItem(item)

        layout.addWidget(self.components_list, 1)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)

        cancel_btn = QPushButton(tr("cancel"))
        cancel_btn.setStyleSheet(self._btn_style_dark())
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        ok_btn = QPushButton(tr("da_apply"))
        ok_btn.setStyleSheet(self._btn_style_primary())
        ok_btn.setDefault(True)
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)

        layout.addLayout(btn_row)

    def _toggle_all(self, state: bool):
        check_state = Qt.CheckState.Checked if state else Qt.CheckState.Unchecked
        for i in range(self.components_list.count()):
            item = self.components_list.item(i)
            item.setCheckState(check_state)

    def get_selected(self):
        selected = []
        for i in range(self.components_list.count()):
            item = self.components_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                selected.append(item.text())
        return selected

    def _btn_style_small(self):
        return """
            QPushButton {
                background-color: #2d2d2d; color: #d4d4d4;
                border: 1px solid #555555; border-radius: 3px;
                padding: 4px 10px;
            }
            QPushButton:hover { background-color: #3d3d3d; }
        """

    def _btn_style_dark(self):
        return """
            QPushButton {
                background-color: #2d2d2d; color: #d4d4d4;
                border: 1px solid #555555; border-radius: 5px;
                padding: 8px 16px;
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
        """


class DetailedAnalysisDialog(QDialog):
    """Главное окно детального анализа оборудования."""

    def __init__(self, parent=None, current_path="", file_paths=None,
                 selected_components=None, vendor=None, project=""):
        super().__init__(parent)
        self.setWindowTitle(tr("da_window_title"))
        self.setMinimumSize(1100, 600)
        self.current_path = current_path
        self.file_paths = file_paths or []
        self.project = project

        self.last_export_path = ""

        if not vendor:
            vendor = self._detect_vendor_from_files()

        self.vendor = vendor

        self._vendor_components = ALL_COMPONENTS.get(self.vendor, [])
        self._vendor_tabs = DETAILS_TABS.get(self.vendor, {})

        if selected_components is not None:
            self.selected_components = list(selected_components)
        else:
            self.selected_components = list(self._vendor_components)

        self._tabs_instances = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        header = QLabel(tr("da_window_title"))
        header.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        layout.addWidget(header)

        hint = QLabel(tr("detailed_analysis_placeholder"))
        hint.setStyleSheet("color: #888;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        source_row = QHBoxLayout()
        source_label = QLabel(tr("da_selected_object"))
        source_label.setStyleSheet("color: #aaa; font-weight: bold;")
        source_row.addWidget(source_label)

        self.lbl_source_path = QLabel(self._format_source_path())
        self.lbl_source_path.setStyleSheet("color: #e0e0e0;")
        self.lbl_source_path.setWordWrap(True)
        source_row.addWidget(self.lbl_source_path, 1)
        layout.addLayout(source_row)

        config_group = QGroupBox(tr("da_params_group"))
        config_layout = QVBoxLayout(config_group)

        select_row = QHBoxLayout()
        self.btn_select_components = QPushButton(tr("da_select_components"))
        self.btn_select_components.setStyleSheet(self._btn_style_dark())
        self.btn_select_components.clicked.connect(self._open_selection_dialog)
        select_row.addWidget(self.btn_select_components)

        select_row.addSpacing(10)

        self.lbl_selected_summary = QLabel()
        self.lbl_selected_summary.setStyleSheet("color: #aaa;")
        self.lbl_selected_summary.setWordWrap(True)
        select_row.addWidget(self.lbl_selected_summary, 1)

        config_layout.addLayout(select_row)
        layout.addWidget(config_group)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #3c3c3c;
                background-color: #1e1e1e;
            }
            QTabBar::tab {
                background-color: #2d2d2d;
                color: #d4d4d4;
                padding: 8px 16px;
                border: 1px solid #3c3c3c;
                border-bottom: none;
            }
            QTabBar::tab:selected {
                background-color: #1e1e1e;
                color: #2196F3;
            }
        """)
        layout.addWidget(self.tabs, 1)

        btn_row = QHBoxLayout()
        
        self.btn_run_analysis = QPushButton(tr("da_run_analysis"))
        self.btn_run_analysis.setStyleSheet(self._btn_style_primary())
        self.btn_run_analysis.setEnabled(False)
        self.btn_run_analysis.clicked.connect(self._on_run_clicked)
        btn_row.addWidget(self.btn_run_analysis)

        self.btn_export_excel = QPushButton(tr("da_export_excel"))
        self.btn_export_excel.setStyleSheet(self._btn_style_dark())
        self.btn_export_excel.setEnabled(False)
        self.btn_export_excel.clicked.connect(self._export_to_excel)
        btn_row.addWidget(self.btn_export_excel)

        self.btn_open_result = QPushButton(tr("da_open_result"))
        self.btn_open_result.setStyleSheet(self._btn_style_dark())
        self.btn_open_result.setEnabled(False)
        self.btn_open_result.clicked.connect(self._open_result_folder)
        btn_row.addWidget(self.btn_open_result)

        btn_row.addStretch(1)

        close_btn = QPushButton(tr("close"))
        close_btn.setStyleSheet(self._btn_style_dark())
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)

        layout.addLayout(btn_row)
        self._update_summary_label()

    def _detect_vendor_from_files(self):
        """Определяет вендора по шапке первого файла. Fallback — 'huawei'."""
        if not self.file_paths:
            return "huawei"
        try:
            with open(self.file_paths[0], "r", encoding="utf-8", errors="ignore") as f:
                head = f.read(5000)
            info = parse_system_info(head)
            vendor = info.get("vendor")
            if vendor and vendor != "unknown":
                return vendor
        except Exception:
            pass
        return "huawei"

    def _format_source_path(self):
        if not self.current_path:
            return f"<i>{tr('analysis_no_source')}</i>"
        name = os.path.basename(os.path.normpath(self.current_path))
        if os.path.isdir(self.current_path):
            return f"<b>{name}</b> ({tr('analysis_folder')})<br><span style='color:#888;'>{self.current_path}</span>"
        else:
            return f"<b>{name}</b> ({tr('analysis_file')})<br><span style='color:#888;'>{self.current_path}</span>"

    def _open_selection_dialog(self):
        dlg = ComponentSelectionDialog(
            self.selected_components,
            self._vendor_components,
            self
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.selected_components = dlg.get_selected()
            self._update_summary_label()

    def _update_summary_label(self):
        count = len(self.selected_components)
        if count == 0:
            self.lbl_selected_summary.setText(tr("da_nothing_selected"))
            self.btn_run_analysis.setEnabled(False)
        else:
            display_list = ", ".join(self.selected_components[:4])
            if count > 4:
                display_list += trf("da_and_more", n=count - 4)
            self.lbl_selected_summary.setText(
                trf("da_selected_summary", count=count, list=display_list)
            )
            self.btn_run_analysis.setEnabled(bool(self.file_paths))

    def _on_run_clicked(self):
        if not self.file_paths:
            QMessageBox.warning(self, tr("da_error"), tr("da_no_files"))
            return

        self.tabs.clear()
        self._tabs_instances.clear()
        analyzed_anything = False

        for comp_name in self.selected_components:
            tab_info = self._vendor_tabs.get(comp_name)
            if not tab_info:
                continue
            TabClass, tab_title = tab_info
            try:
                tab_instance = TabClass(self.file_paths, self)
                self.tabs.addTab(tab_instance, tab_title)
                self._tabs_instances[comp_name] = tab_instance
                analyzed_anything = True
            except Exception as e:
                print(f"Ошибка при создании вкладки {comp_name}: {e}")
                QMessageBox.warning(
                    self, tr("da_error"),
                    trf("da_tab_create_error", name=comp_name, e=e)
                )

        if not analyzed_anything:
            QMessageBox.information(self, tr("da_window_title"), tr("da_no_logic"))
            self.btn_export_excel.setEnabled(False)
        else:
            self.btn_export_excel.setEnabled(True)
            self.tabs.setCurrentIndex(0)

    def _export_to_excel(self):
        if not self._tabs_instances:
            QMessageBox.warning(self, tr("da_export"), tr("da_no_export_data"))
            return

        from Core.Core_Aggregator import DetailsExcelExporter

        if os.path.isdir(self.current_path):
            output_dir = self.current_path
        else:
            output_dir = os.path.dirname(self.current_path)

        try:
            exporter = DetailsExcelExporter()

            export_data = {}
            for key, tab in self._tabs_instances.items():
                data = tab.get_export_data()
                if data:
                    export_data[key] = data

            result_path = exporter.export_all(
                export_data, output_dir, project=self.project
            )

            self.last_export_path = result_path
            self.btn_open_result.setEnabled(bool(result_path and os.path.exists(result_path)))

            if self.parent() and hasattr(self.parent(), "settings"):
                auto_open = self.parent().settings.value("General/auto_open_details", False, type=bool)
                if auto_open:
                    open_in_system(result_path)

            QMessageBox.information(
                self, tr("da_export_done_title"),
                trf("da_export_done_text", path=result_path)
            )
        except Exception as e:
            QMessageBox.critical(
                self, tr("da_export_error"),
                trf("da_export_save_failed", e=e)
            )

    def _open_result_folder(self):
        if not self.last_export_path:
            QMessageBox.warning(self, tr("da_open_result"), tr("da_result_not_ready"))
            return

        if not os.path.exists(self.last_export_path):
            QMessageBox.warning(
                self, tr("da_open_result"),
                trf("da_file_not_found", path=self.last_export_path)
            )
            return

        if not open_in_system(os.path.dirname(self.last_export_path)):
            QMessageBox.critical(
                self, tr("da_open_result"),
                trf("da_open_folder_failed", path=self.last_export_path)
            )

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