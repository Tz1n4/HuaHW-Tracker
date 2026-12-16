#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Core_Export_Excel_Recheck.py — перерасчёт готового ЗИП-отчёта по CRM2.

Читает существующий .xlsx (форма ЗИП), находит дочерние строки
(Part Number в колонке M), запрашивает CRM2 (Ready + REF + аналоги)
и обновляет Q / R / S / N. Корневые строки (оборудование, M пусто)
не трогаются.

Результат сохраняется в новый файл:
  {имя}_перерасчёт_{timestamp}.xlsx
"""

import os
from collections import Counter
from datetime import datetime

import openpyxl

from Utils.Utils_Constants import (
    COL_CUSTOMER,
    COL_SYS_NAME, COL_VENDOR, COL_MODEL, COL_SN,
    COL_PART_ZIP, COL_COMMENT, COL_QTY_STOCK, COL_DELTA, COL_QTY_BUY,
    DELTA_FORMULA_TEMPLATE, BUY_FORMULA_TEMPLATE,
    TIMESTAMP_FORMAT,
)
from Utils.Utils_Regex_Helpers import sanitize_for_filename


# ==============================================================================
# КЛЮЧЕВЫЕ СЛОВА ЗАГОЛОВКОВ (строка 1, A–T)
# ==============================================================================

_TEMPLATE_KEYWORDS = {
    1:  ("п/п", "№", "n"),
    2:  ("заказчик",),
    3:  ("проект",),
    4:  ("город", "локация"),
    5:  ("адрес",),
    6:  ("наименование оборудования",),
    7:  ("вендор",),
    8:  ("модель",),
    9:  ("серийн", "сериный"),
    10: ("артикул",),
    11: ("наименование зип",),
    12: ("тип зип",),
    13: ("part number зип", "partnumberзип", "part number"),
    14: ("комментарий",),
    15: ("количество на единицу", "кол-во на единицу"),
    16: ("необходимо в зип",),
    17: ("кол-во на складах", "количество на складах"),
    18: ("отклонение",),
    19: ("количество в закуп",),
    20: ("основание",),
}


# ==============================================================================
# ВСПОМОГАТЕЛЬНЫЕ
# ==============================================================================

def _norm(v):
    """Нормализация строки для сравнения заголовков (lower, без пунктуации)."""
    if v is None:
        return ""
    s = str(v).lower().replace("ё", "е")
    for ch in ".,:;!?()-—–\"'«»/\\":
        s = s.replace(ch, " ")
    return " ".join(s.split())


def _normalize_fill(cell):
    """Возвращает строковый ключ цвета заливки ячейки (rgb/theme/indexed/None)."""
    fill = getattr(cell, "fill", None)
    if not fill or fill.fill_type in (None, "none"):
        return "none"

    fg = getattr(fill, "fgColor", None)
    if fg is not None:
        if fg.type == "rgb" and fg.rgb:
            return str(fg.rgb).upper()
        if fg.type == "theme" and fg.theme is not None:
            return f"theme:{fg.theme}"
        if fg.type == "indexed" and fg.indexed is not None:
            return f"indexed:{fg.indexed}"
    return "unknown"


def _detect_row_colors(ws):
    """
    Частотный анализ цветов заливки по строкам (со 2-й).
    Возвращает (root_colors, child_color).
    Используется как fallback (когда M и A не дают однозначного ответа).
    """
    max_row = ws.max_row
    counts = Counter()

    for row in range(2, max_row + 1):
        color = _normalize_fill(ws.cell(row=row, column=1))
        counts[color] += 1

    if not counts:
        return set(), None

    child_color, _ = counts.most_common(1)[0]
    root_colors = {c for c in counts if c != child_color}

    root_rows_count = sum(counts[c] for c in root_colors)
    child_rows_count = counts[child_color]
    if root_rows_count > child_rows_count:
        root_colors = {child_color}
        if len(counts) > 1:
            child_color = counts.most_common(2)[1][0]
        else:
            child_color = None

    return root_colors, child_color


def _is_root_row(ws, row, root_colors):
    """
    Определяет, корневая ли строка (оборудование).

    Приоритет:
      1) M (Part Number ЗИП): заполнен → запчасть;
         пусто → кандидат в корневые.
      2) A: целое → корневая; с точкой → запчасть.
      3) цвет: корневой цвет → корневая.
    """
    m_val = ws.cell(row=row, column=COL_PART_ZIP).value
    m_str = str(m_val).strip() if m_val is not None else ""
    m_filled = bool(m_str) and m_str != "N/A"

    if m_filled:
        return False

    a_val = ws.cell(row=row, column=1).value
    a_str = str(a_val).strip() if a_val is not None else ""
    if a_str:
        if "." in a_str:
            return False
        if a_str.isdigit():
            return True

    color = _normalize_fill(ws.cell(row=row, column=1))
    if color in root_colors:
        return True

    return False


def _is_child_with_bom(ws, row):
    """True, если в строке M заполнен (есть Part Number ЗИП)."""
    m_val = ws.cell(row=row, column=COL_PART_ZIP).value
    if m_val is None:
        return False
    s = str(m_val).strip()
    return bool(s) and s != "N/A"


def _append_analogs_to_comment(existing_text, analogs):
    """
    Дописывает блок аналогов в комментарий N (в конец, через '\\n\\n').
    Существующий текст сохраняется.
    analogs: [{"part_number": str, "qty": int}, ...]
    """
    if not analogs:
        return existing_text or ""

    lines = ["Просчитано с учётом аналогов:"]
    for a in analogs:
        lines.append(f"{a['part_number']} ({a['qty']} шт.)")
    block = "\n".join(lines)

    existing = (existing_text or "").rstrip()
    if existing:
        return existing + "\n\n" + block
    return block


def _build_output_path(file_path):
    """Возвращает путь {имя}_перерасчёт_{timestamp}.xlsx рядом с исходным."""
    directory = os.path.dirname(os.path.abspath(file_path))
    base = os.path.splitext(os.path.basename(file_path))[0]
    base = sanitize_for_filename(base)
    ts = datetime.now().strftime(TIMESTAMP_FORMAT)
    filename = f"{base}_перерасчёт_{ts}.xlsx"
    return os.path.join(directory, filename)


def _check_template(ws):
    """
    Проверка формы ЗИП: заголовки строки 1 (A–T) содержат ожидаемые ключевые слова.
    Возвращает (ok, error_message).
    """
    missing = []
    for col, keywords in _TEMPLATE_KEYWORDS.items():
        val = _norm(ws.cell(row=1, column=col).value)
        if not any(_norm(kw) in val for kw in keywords):
            missing.append(f"{col}: {ws.cell(row=1, column=col).value!r}")

    if missing:
        return False, "Не похоже на форму ЗИП. Не найдены заголовки: " + "; ".join(missing)

    return True, ""


def _find_zip_sheet(wb):
    """
    Перебирает листы в порядке wb.worksheets и возвращает первый,
    который проходит _check_template. Имя листа не важно.
    Возвращает (ws, error_message). Если не найден — ws=None.
    """
    errors = []
    for ws in wb.worksheets:
        ok, err = _check_template(ws)
        if ok:
            return ws, ""
        errors.append(f"'{ws.title}': {err}")

    return None, "Не найден лист с формой ЗИП. " + " | ".join(errors[:3])


# ==============================================================================
# ПУБЛИЧНЫЙ API
# ==============================================================================

def inspect_zip_file(file_path):
    """
    Лёгкое чтение файла (без перерасчёта): проверка шаблона и сбор
    списка систем для таблицы в окне.

    Возвращает dict:
      {
        "ok": bool,
        "error": str,
        "systems": [...],
        "customer": str,   # из B2 (или "")
      }
    """
    if not os.path.exists(file_path):
        return {"ok": False, "error": f"Файл не найден: {file_path}", "systems": [], "customer": ""}

    try:
        wb = openpyxl.load_workbook(file_path, data_only=False)
    except Exception as e:
        return {"ok": False, "error": f"Не удалось открыть файл: {e}", "systems": [], "customer": ""}

    ws, err = _find_zip_sheet(wb)
    if ws is None:
        wb.close()
        return {"ok": False, "error": err, "systems": [], "customer": ""}

    # заказчик — из B2
    cell_b2 = ws.cell(row=2, column=COL_CUSTOMER).value
    customer = str(cell_b2).strip() if cell_b2 is not None else ""

    root_colors, _ = _detect_row_colors(ws)

    systems = []
    current = None

    for row in range(2, ws.max_row + 1):
        if _is_root_row(ws, row, root_colors):
            if current is not None:
                systems.append(current)
            current = {
                "name": ws.cell(row=row, column=COL_SYS_NAME).value or "",
                "vendor": ws.cell(row=row, column=COL_VENDOR).value or "",
                "model": ws.cell(row=row, column=COL_MODEL).value or "",
                "serial": ws.cell(row=row, column=COL_SN).value or "",
                "components": 0,
            }
        else:
            if current is not None and _is_child_with_bom(ws, row):
                current["components"] += 1

    if current is not None:
        systems.append(current)

    wb.close()
    return {"ok": True, "error": "", "systems": systems, "customer": customer}


def recheck_zip_file(file_path, checker, progress_callback=None):
    """
    Перерасчёт ЗИП-отчёта по CRM2.

    :param file_path: путь к .xlsx (форма ЗИП)
    :param checker: CRMChecker (с get_stock_info)
    :param progress_callback: опциональный callback (text, percent)
    :return: dict {ok, error, output_path, updated_rows}
    """
    def _notify(text, percent):
        if progress_callback:
            progress_callback(text, percent)

    if not os.path.exists(file_path):
        return {"ok": False, "error": f"Файл не найден: {file_path}", "output_path": "", "updated_rows": 0}

    _notify("Открытие файла...", 5)

    try:
        wb = openpyxl.load_workbook(file_path, data_only=False)
    except Exception as e:
        return {"ok": False, "error": f"Не удалось открыть файл: {e}", "output_path": "", "updated_rows": 0}

    ws, err = _find_zip_sheet(wb)
    if ws is None:
        wb.close()
        return {"ok": False, "error": err, "output_path": "", "updated_rows": 0}

    root_colors, _ = _detect_row_colors(ws)

    rows_to_process = []
    for row in range(2, ws.max_row + 1):
        if _is_root_row(ws, row, root_colors):
            continue
        if _is_child_with_bom(ws, row):
            rows_to_process.append(row)

    total = len(rows_to_process)
    if total == 0:
        wb.close()
        return {"ok": False, "error": "Нет строк с Part Number (M) для перерасчёта.", "output_path": "", "updated_rows": 0}

    cache = {}
    updated = 0

    for idx, row in enumerate(rows_to_process, start=1):
        bom = str(ws.cell(row=row, column=COL_PART_ZIP).value).strip()

        if bom not in cache:
            try:
                cache[bom] = checker.get_stock_info(bom)
            except Exception:
                cache[bom] = {"total": 0, "base": 0, "analogs": []}

        info = cache[bom]

        # Q
        ws.cell(row=row, column=COL_QTY_STOCK).value = info.get("total", 0)

        # R / S — формулы (перезаписываем всегда)
        ws.cell(row=row, column=COL_DELTA).value = DELTA_FORMULA_TEMPLATE.format(row=row)
        ws.cell(row=row, column=COL_QTY_BUY).value = BUY_FORMULA_TEMPLATE.format(row=row)

        # N — дописываем блок аналогов
        analogs = info.get("analogs") or []
        if analogs:
            existing = ws.cell(row=row, column=COL_COMMENT).value or ""
            ws.cell(row=row, column=COL_COMMENT).value = _append_analogs_to_comment(existing, analogs)

        updated += 1

        percent = 10 + int((idx / total) * 85)
        _notify(f"Перерасчёт {idx}/{total}...", percent)

    _notify("Сохранение...", 97)

    output_path = _build_output_path(file_path)
    try:
        wb.save(output_path)
    except Exception as e:
        wb.close()
        return {"ok": False, "error": f"Не удалось сохранить файл: {e}", "output_path": "", "updated_rows": 0}

    wb.close()
    _notify("Готово", 100)

    return {
        "ok": True,
        "error": "",
        "output_path": output_path,
        "updated_rows": updated,
    }