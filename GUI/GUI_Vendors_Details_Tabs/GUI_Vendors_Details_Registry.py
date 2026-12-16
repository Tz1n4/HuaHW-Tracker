#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI_Vendors_Details_Registry.py — реестр вкладок детального анализа по вендорам.

Здесь только GUI-часть: какой компонент → какая вкладка (TabClass) и как она называется.
Логика парсинга деталей лежит в Vendors/<vendor>/..._Imports.py.

Использование:
    from GUI.GUI_Vendors_Details_Tabs.GUI_Vendors_Details_Registry import (
        DETAILS_TABS, ALL_COMPONENTS
    )
"""

# ---------------------------------------------------------------------------
# Huawei Storage
# ---------------------------------------------------------------------------

from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_Controller_Tab import ControllerDetailsTab
from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_Exp_Module_Tab import ExpModuleTab
from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_Disk_Drive_Tab import DiskDriveTab
from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_BBU_Tab import BBUDetailsTab
from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_IO_Tab import IOTab
from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_PSU_Tab import PSUTab
from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_DAE_Tab import DAETab
from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_DSW_Tab import DSWTab
from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_Fan_Tab import FanTab
from GUI.GUI_Vendors_Details_Tabs.GUI_Huawei_Details_Tabs.GUI_Huawei_Storage.GUI_Huawei_Storage_Details_SFP_Tab import SFPTab

# component_name -> (TabClass, tab_title)
_HUAWEI_DETAILS_TABS = {
    "Controller":       (ControllerDetailsTab, "🧠 Controller"),
    "Expansion Board":  (ExpModuleTab,         "🔌 Exp_Module"),
    "Disk":             (DiskDriveTab,         "💽 Disk Drive"),
    "BBU":              (BBUDetailsTab,        "🔋 BBU"),
    "I/O Module":       (IOTab,                "🔗 IO Module"),
    "Power Supply":     (PSUTab,               "⚡ PSU"),
    "Enclosure":        (DAETab,               "📦 DAE"),
    "Data Switch":      (DSWTab,               "🌐 Data Switch"),
    "Fan":              (FanTab,               "🌀 Fan"),
    "SFP Module":       (SFPTab,               "🔌 SFP"),
}

_HUAWEI_ALL_COMPONENTS = [
    "Controller", "Disk", "Power Supply", "BBU", "Fan",
    "I/O Module", "Expansion Board", "SFP Module", "Enclosure",
]

# ---------------------------------------------------------------------------
# Реестры по вендорам
# ---------------------------------------------------------------------------

DETAILS_TABS = {
    "huawei": _HUAWEI_DETAILS_TABS,
}

ALL_COMPONENTS = {
    "huawei": _HUAWEI_ALL_COMPONENTS,
}