#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Utils_Regex_Helpers.py — хелперы для регулярных выражений и санитизации.
"""

import re


# ==============================================================================
# САНИТИЗАЦИЯ ДЛЯ EXCEL (ячейки)
# ==============================================================================

def sanitize_for_excel(value):
    """Удаляет непечатаемые символы, непригодные для записи в Excel."""
    if value is None:
        return ""
    s = str(value)
    # Удаляем control-символы, кроме \t \n \r (они в Excel допустимы в тексте)
    s = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', '', s)
    return s


# ==============================================================================
# САНИТИЗАЦИЯ ДЛЯ ИМЁН ФАЙЛОВ (Windows)
# ==============================================================================

_WIN_FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1F]')
_WIN_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def sanitize_for_filename(value, max_len=80):
    """
    Убирает символы, запрещённые в именах файлов Windows, и режет длину.
    Пробелы/точки в конце обрезаются. Зарезервированные имена (CON, PRN, ...) — экранируются.
    """
    if not value:
        return ""

    s = str(value)
    s = _WIN_FORBIDDEN.sub("_", s)       # запрещённые → '_'
    s = s.strip().rstrip(" .")           # пробелы/точки в конце
    s = re.sub(r"\s+", " ", s)           # схлопнуть пробелы
    s = s[:max_len].rstrip(" .")

    if s.upper() in _WIN_RESERVED:
        s = s + "_"

    return s


# ==============================================================================
# ИЗВЛЕЧЕНИЕ ПОЛЕЙ E-LABEL
# ==============================================================================

def extract_label_fields(block):
    """
    Извлекает Description / BarCode / Item из блока Electronic Label.
    Возвращает dict с ключами description, barcode, item (значения "N/A" при отсутствии).
    """
    result = {"description": "N/A", "barcode": "N/A", "item": "N/A"}
    if not block:
        return result

    m = re.search(r'Description\s*[:=]\s*(.+)', block)
    if m:
        result["description"] = m.group(1).strip()

    m = re.search(r'BarCode\s*[:=]\s*(\S+)', block)
    if m:
        result["barcode"] = m.group(1).strip()

    m = re.search(r'Item\s*[:=]\s*(\S+)', block)
    if m:
        result["item"] = m.group(1).strip()

    return result


# ==============================================================================
# ИЗВЛЕЧЕНИЕ BOM ИЗ СЕРИЙНОГО НОМЕРА
# ==============================================================================

def extract_bom_from_serial(serial):
    """
    Пытается вытащить BOM из серийного номера (первые 8 символов после префикса).
    Используется как fallback, если Item в Elabel отсутствует.
    """
    if not serial or serial == "N/A":
        return "N/A"
    s = str(serial).strip()
    # Например, SN: 210235... → BOM: 021235... или фрагмент
    # Здесь — упрощённо: если SN начинается с цифр и длина >= 10, берём срез.
    if len(s) >= 10 and s[:6].isdigit():
        return s[2:10]
    return "N/A"


# ==============================================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ДЛЯ ПАРСЕРОВ
# ==============================================================================

def make_name_from_label(lbl, fallback_text="N/A"):
    """Возвращает description из Elabel или fallback."""
    desc = lbl.get("description", "N/A")
    if desc and desc != "N/A":
        return desc
    return fallback_text


def make_bom_from_label_or_serial(lbl, serial=None):
    """Возвращает item из Elabel, иначе — BOM из серийного номера."""
    item = lbl.get("item", "N/A")
    if item and item != "N/A":
        return item
    return extract_bom_from_serial(serial)


# ==============================================================================
# ИЗВЛЕЧЕНИЕ PART NUMBER ОБОРУДОВАНИЯ (из серийного номера СХД)
# ==============================================================================

def extract_part_number_from_serial(serial):
    """
    Извлекает part number оборудования из серийного номера СХД.
    По историческим причинам — это фрагмент SN[2:10] (как было в проекте).
    """
    if not serial or serial == "N/A":
        return ""
    s = str(serial).strip()
    if len(s) >= 10:
        return s[2:10]
    return ""