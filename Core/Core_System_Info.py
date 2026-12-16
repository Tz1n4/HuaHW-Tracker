#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Core_System_Info.py — разбор шапки лога и определение версии системы.
"""

import re


# ==============================================================================
# 1. БАЗОВЫЙ ПАРСИНГ ПОЛЕЙ ШАПКИ
# ==============================================================================

def parse_system_info(content):
    """
    Извлекает поля System Name, Serial, Model, Version из содержимого лога.
    Возвращает dict с ключами: vendor, name, serial, model, version, location, fw.
    """
    vendor = detect_vendor(content)

    if vendor == "huawei":
        return _parse_huawei_system_info(content)

    # На будущее: elif vendor == "hpe": ...
    return {
        "vendor":   vendor or "unknown",
        "name":     "N/A",
        "serial":   "N/A",
        "model":    "N/A",
        "location": "N/A",
        "fw":       "",
        "version":  "Unknown",
    }


def _parse_huawei_system_info(content):
    """Разбор шапки лога Huawei."""
    m = re.search(r'System Name:\s*(.+)', content)
    name = m.group(1).strip() if m else "N/A"

    m = re.search(r'Product Serial Number:\s*(.+)', content)
    serial = m.group(1).strip() if m else "N/A"

    m = re.search(r'Product Model:\s*(.+)', content)
    model = m.group(1).strip() if m else "N/A"

    m = re.search(r'Product Version:\s*(.+)', content)
    fw = m.group(1).strip() if m else ""

    m = re.search(r'System Location:\s*(.+)', content)
    location = m.group(1).strip() if m else "N/A"

    version = detect_version(model=model, fw=fw, content=content)

    return {
        "vendor":   "huawei",
        "name":     name,
        "serial":   serial,
        "model":    model,
        "location": location,
        "fw":       fw,
        "version":  version,
    }


# ==============================================================================
# 2. ОПРЕДЕЛЕНИЕ ВЕНДОРА
# ==============================================================================

def detect_vendor(content):
    """
    Определяет вендора по маркерам в тексте лога.
    Пока поддерживается только Huawei (по маркерам OceanStor / Dorado / Product Model).
    """
    if not content:
        return "unknown"

    markers_huawei = (
        "OceanStor", "Dorado", "Product Model:", "Product Serial Number:",
        "Control Board(", "Controller ID:"
    )
    for marker in markers_huawei:
        if marker in content:
            return "huawei"

    return "unknown"


# ==============================================================================
# 3. ОПРЕДЕЛЕНИЕ ВЕРСИИ СИСТЕМЫ (Huawei)
# ==============================================================================

def detect_version(model, fw, content):
    """
    Определяет версию системы Huawei по трём источникам (в порядке приоритета):
    1) Product Model ("OceanStor Dorado 8000 V6" → V6)
    2) Product Version ("V600R005C27" → V6)
    3) Содержимое ("Control Board(", "Controller ID:" + "sfp info:" и т.д.)
    """
    if model and model != "N/A":
        m = re.search(r'\bV(\d)\b', model)
        if m:
            return f"V{m.group(1)}"

    if fw:
        m = re.match(r'^V(\d)', fw.strip())
        if m:
            return f"V{m.group(1)}"

    if "Control Board(" in content:
        return "V6"

    if (
        "Enclosure Info" in content
        and "Electronic Label" in content
        and "Controller ID:" in content
    ):
        return "V5"

    if "Controller ID:" in content and "sfp info:" in content:
        return "V3"
    if "Controller ID:" in content:
        return "V5"

    return "Unknown"