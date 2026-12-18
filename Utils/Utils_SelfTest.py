#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Utils_SelfTest.py — self-test для UniHW-Parser (под новую структуру).
"""

import os
import sys
from datetime import datetime


def _file_info(script_dir, rel_path):
    """Возвращает 'rel_path, size, date' для файла (или 'NOT FOUND')."""
    full = os.path.join(script_dir, rel_path)
    if not os.path.exists(full):
        return "NOT FOUND"
    try:
        st = os.stat(full)
        size_kb = st.st_size / 1024
        dt = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d")
        if size_kb < 1:
            size_str = f"{st.st_size} B"
        else:
            size_str = f"{size_kb:.1f} KB"
        return f"{rel_path}, {size_str}, {dt}"
    except Exception:
        return f"{rel_path}, N/A"


def run_checks(test_file=None):
    results = []

    def add(group, label, ok, extra="", subgroup=""):
        results.append({
            "group": group,
            "subgroup": subgroup,
            "label": label,
            "ok": bool(ok),
            "extra": extra,
        })

    script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # --------------------------------------------------------------------------
    # PYTHON И ЗАВИСИМОСТИ
    # --------------------------------------------------------------------------
    add("Python", "Python interpreter", True, f"v{sys.version.split()[0]}")

    try:
        from PyQt6.QtCore import QT_VERSION_STR
        add("Python", "PyQt6 (Qt)", True, f"Qt {QT_VERSION_STR}")
    except ImportError as e:
        add("Python", "PyQt6 (Qt)", False, str(e))

    try:
        import openpyxl
        add("Python", "openpyxl", True, f"v{openpyxl.__version__}")
    except ImportError as e:
        add("Python", "openpyxl", False, str(e))

    try:
        import sqlite3
        add("Python", "sqlite3", True, f"v{sqlite3.sqlite_version}")
    except ImportError as e:
        add("Python", "sqlite3", False, str(e))

    try:
        import requests
        add("Python", "requests", True, f"v{requests.__version__}")
    except ImportError as e:
        add("Python", "requests", False, str(e))

    # --------------------------------------------------------------------------
    # ФАЙЛЫ ПРОЕКТА (HW-Tracker Files)
    # --------------------------------------------------------------------------
    add("HW-Tracker Files", "Script folder in sys.path", script_dir in sys.path, script_dir)

    files_structure = {
        "Core": {
            "Core/Core_Aggregator.py": "Core_Aggregator",
            "Core/Core_Dispatcher.py": "Core_Dispatcher",
            "Core/Core_System_Info.py": "Core_System_Info",
            "Core/Core_CRM_Checker.py": "Core_CRM_Checker",
            "Core/Core_Update_Checker.py": "Core_Update_Checker",
        },
        "Core_Export_Excel": {
            "Core/Core_Export_Excel/Core_Export_Excel_ZIP.py": "Core_Export_Excel_ZIP",
            "Core/Core_Export_Excel/Core_Export_Excel_Details.py": "Core_Export_Excel_Details",
            "Core/Core_Export_Excel/Core_Export_Excel_Recheck.py": "Core_Export_Excel_Recheck",
        },
        "GUI": {
            "GUI/GUI_App.py": "GUI_App",
            "GUI/GUI_Main.py": "GUI_Main",
            "GUI/GUI_Settings.py": "GUI_Settings",
            "GUI/GUI_Workers.py": "GUI_Workers",
            "GUI/GUI_Styles.py": "GUI_Styles",
        },
        "GUI_Dialogs": {
            "GUI/GUI_Dialogs/GUI_Dialog_Detailed_Analysis.py": "GUI_Dialog_Detailed_Analysis",
            "GUI/GUI_Dialogs/GUI_Dialog_Customer.py": "GUI_Dialog_Customer",
            "GUI/GUI_Dialogs/GUI_Dialog_ZIP_Recheck.py": "GUI_Dialog_ZIP_Recheck",
        },
        "GUI_Details_Tabs": {
            "GUI/GUI_Vendors_Details_Tabs/GUI_Vendors_Details_Base_Tab.py": "GUI_Vendors_Details_Base_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Vendors_Details_Registry.py": "GUI_Vendors_Details_Registry",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_BBU_Tab.py": "GUI_Huawei_Storage_Details_BBU_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_Controller_Tab.py": "GUI_Huawei_Storage_Details_Controller_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_DAE_Tab.py": "GUI_Huawei_Storage_Details_DAE_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_Disk_Drive_Tab.py": "GUI_Huawei_Storage_Details_Disk_Drive_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_DSW_Tab.py": "GUI_Huawei_Storage_Details_DSW_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_Exp_Module_Tab.py": "GUI_Huawei_Storage_Details_Exp_Module_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_Fan_Tab.py": "GUI_Huawei_Storage_Details_Fan_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_IO_Tab.py": "GUI_Huawei_Storage_Details_IO_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_PSU_Tab.py": "GUI_Huawei_Storage_Details_PSU_Tab",
            "GUI/GUI_Vendors_Details_Tabs/GUI_Huawei_Details_Tabs/GUI_Huawei_Storage/GUI_Huawei_Storage_Details_SFP_Tab.py": "GUI_Huawei_Storage_Details_SFP_Tab",
        },
        "Vendors/Huawei": {
            "Vendors/Huawei/Huawei_Imports.py": "Huawei_Imports",
            "Vendors/Huawei/Huawei_ZIP_Parsers/Huawei_ZIP_Parser_Storage_V3.py": "Huawei_ZIP_Parser_Storage_V3",
            "Vendors/Huawei/Huawei_ZIP_Parsers/Huawei_ZIP_Parser_Storage_V5.py": "Huawei_ZIP_Parser_Storage_V5",
            "Vendors/Huawei/Huawei_ZIP_Parsers/Huawei_ZIP_Parser_Storage_V6.py": "Huawei_ZIP_Parser_Storage_V6",
        },
        "Vendors/Huawei/Details": {
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_BBU.py": "Huawei_Details_Parser_BBU",
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_Controller.py": "Huawei_Details_Parser_Controller",
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_DAE.py": "Huawei_Details_Parser_DAE",
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_Disk_Drive.py": "Huawei_Details_Parser_Disk_Drive",
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_DSW.py": "Huawei_Details_Parser_DSW",
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_Exp_Module.py": "Huawei_Details_Parser_Exp_Module",
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_Fan.py": "Huawei_Details_Parser_Fan",
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_IO.py": "Huawei_Details_Parser_IO",
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_PSU.py": "Huawei_Details_Parser_PSU",
            "Vendors/Huawei/Huawei_Details_Parsers/Huawei_Details_Parser_SFP.py": "Huawei_Details_Parser_SFP",
        },
        "Utils": {
            "Utils/Utils_Constants.py": "Utils_Constants",
            "Utils/Utils_Locale.py": "Utils_Locale",
            "Utils/Utils_Logger.py": "Utils_Logger",
            "Utils/Utils_Regex_Helpers.py": "Utils_Regex_Helpers",
            "Utils/Utils_SelfTest.py": "Utils_SelfTest",
            "Utils/Utils_System.py": "Utils_System",
            "Utils/Utils_Settings.py": "Utils_Settings",
        },
    }

    for subgroup, files in files_structure.items():
        for path, name in files.items():
            exists = os.path.exists(os.path.join(script_dir, path))
            extra = _file_info(script_dir, path) if exists else "NOT FOUND"
            add("HW-Tracker Files", name, exists, extra=extra, subgroup=subgroup)

    # --------------------------------------------------------------------------
    # ШАБЛОНЫ EXCEL (Templates Files)
    # --------------------------------------------------------------------------
    templates_dir_rel = os.path.join("Core", "Core_Export_Excel", "Export_Excel_Templates")

    for fname in ("Export_Excel_Template_ZIP.xlsx", "Export_Excel_Template_Details.xlsx"):
        rel_path = os.path.join(templates_dir_rel, fname)
        exists = os.path.exists(os.path.join(script_dir, rel_path))
        extra = _file_info(script_dir, rel_path) if exists else "NOT FOUND"
        add("Templates Files", fname, exists, extra=extra)

    return results