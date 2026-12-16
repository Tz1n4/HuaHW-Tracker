#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI_Huawei_Storage_Details_Disk_Drive_Tab.py — заглушка вкладки детального анализа.
"""

from GUI.GUI_Vendors_Details_Tabs.GUI_Vendors_Details_Base_Tab import BaseDetailsTab


class DiskDriveTab(BaseDetailsTab):
    def __init__(self, file_paths=None, parent=None):
        super().__init__(parent)
        self.file_paths = file_paths or []
        self.setup_columns(["ID (Слот)", "Health Status", "Running Status"])
