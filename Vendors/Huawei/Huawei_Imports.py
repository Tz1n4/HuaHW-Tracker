#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Huawei_Imports.py — единая точка импорта всего, что относится к Huawei (логика).

Здесь собраны:
  - ZIP-парсеры (V3/V5/V6),
  - детальные парсеры (BBU, Controller, ...).

GUI-вкладки сюда НЕ входят — они в GUI_Vendors_Details_Registry.py.
"""

# ---------------------------------------------------------------------------
# ZIP-парсеры (логи СХД)
# ---------------------------------------------------------------------------

from Vendors.Huawei.Huawei_ZIP_Parsers.Huawei_ZIP_Parser_Storage_V3 import V3Parser
from Vendors.Huawei.Huawei_ZIP_Parsers.Huawei_ZIP_Parser_Storage_V5 import V5Parser
from Vendors.Huawei.Huawei_ZIP_Parsers.Huawei_ZIP_Parser_Storage_V6 import V6Parser

PARSERS = {
    "V3": V3Parser,
    "V5": V5Parser,
    "V6": V6Parser,
}

# ---------------------------------------------------------------------------
# Детальные парсеры (логика)
# ---------------------------------------------------------------------------

from Vendors.Huawei.Huawei_Details_Parsers.Huawei_Details_Parser_BBU import parse_bbu_details
from Vendors.Huawei.Huawei_Details_Parsers.Huawei_Details_Parser_Controller import parse_controller_details
# по мере готовности добавить: DAE, Disk_Drive, DSW, Exp_Module, Fan, IO, PSU, SFP