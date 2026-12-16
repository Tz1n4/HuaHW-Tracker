#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Core_Aggregator.py — единый агрегатор импортов для Core.

Собирает вендорские парсеры (логика) и реэкспортирует общее
(SystemInfo, Export, CRM). GUI-вкладки сюда НЕ входят.
"""

# ---------------------------------------------------------------------------
# System Info
# ---------------------------------------------------------------------------

from Core.Core_System_Info import parse_system_info

# ---------------------------------------------------------------------------
# Вендоры (логика)
# ---------------------------------------------------------------------------

from Vendors.Huawei.Huawei_Imports import PARSERS as HUAWEI_PARSERS

# Реестр: vendor -> version -> ParserClass
PARSERS = {
    "huawei": HUAWEI_PARSERS,
}

# ---------------------------------------------------------------------------
# Экспорт Excel
# ---------------------------------------------------------------------------

from Core.Core_Export_Excel.Core_Export_Excel_ZIP import ExcelExporter
from Core.Core_Export_Excel.Core_Export_Excel_Details import DetailsExcelExporter

# ---------------------------------------------------------------------------
# CRM2
# ---------------------------------------------------------------------------

from Core.Core_CRM_Checker import CRMChecker