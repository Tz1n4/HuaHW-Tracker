#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Utils_Settings.py — работа с файлом Settings.ini в обход багов QSettings.
"""

import os

_SETTINGS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "Settings.ini"
)


# ---------------------------------------------------------------------------
# ВНУТРЕННИЕ ХЕЛПЕРЫ
# ---------------------------------------------------------------------------

def _read_str(key, default=""):
    try:
        if os.path.exists(_SETTINGS_PATH):
            with open(_SETTINGS_PATH, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith(f"{key}="):
                        return line.split("=", 1)[1].strip()
    except Exception:
        pass
    return default


def _write_str(key, value):
    try:
        lines = []
        if os.path.exists(_SETTINGS_PATH):
            with open(_SETTINGS_PATH, "r", encoding="utf-8") as f:
                lines = f.readlines()

        found = False
        for i, line in enumerate(lines):
            if line.strip().startswith(f"{key}="):
                lines[i] = f"{key}={value}\n"
                found = True
                break

        if not found:
            insert_at = 0
            for i, line in enumerate(lines):
                if line.strip().startswith("["):
                    insert_at = i + 1
                    break
            lines.insert(insert_at, f"{key}={value}\n")

        with open(_SETTINGS_PATH, "w", encoding="utf-8") as f:
            f.writelines(lines)
    except Exception as e:
        print(f"Failed to write {key} to ini: {e}")


def _read_bool(key, default=False):
    val = _read_str(key, "").lower()
    if val in ("true", "1", "yes"):
        return True
    if val in ("false", "0", "no"):
        return False
    return default


def _write_bool(key, value):
    _write_str(key, "true" if value else "false")


def _read_int(key, default=0):
    val = _read_str(key, "")
    try:
        return int(val)
    except Exception:
        return default


def _write_int(key, value):
    _write_str(key, str(value))


# ---------------------------------------------------------------------------
# РЕЖИМ РАБОТЫ
# ---------------------------------------------------------------------------

def read_mode():
    return _read_str("mode", "single") or "single"


def write_mode(is_batch):
    _write_str("mode", "batch" if is_batch else "single")


# ---------------------------------------------------------------------------
# ДЕТАЛЬНЫЕ КОМПОНЕНТЫ
# ---------------------------------------------------------------------------

def read_components():
    val = _read_str("detailed_components", "")
    if val:
        val = val.replace('"', '').replace("'", "")
        return [item.strip() for item in val.split(",") if item.strip()]
    return ["Controller", "Disk", "Power Supply", "BBU", "Fan",
            "I/O Module", "Expansion Board", "SFP Module", "Enclosure"]


def write_components(components):
    _write_str("detailed_components", ",".join(components))


# ---------------------------------------------------------------------------
# CRM2
# ---------------------------------------------------------------------------

def read_crm_enabled():
    """Читает флаг использования CRM2."""
    return _read_bool("crm_enabled", False)


def write_crm_enabled(value):
    """Пишет флаг использования CRM2."""
    _write_bool("crm_enabled", value)


def read_crm_token():
    """Читает токен CRM2."""
    return _read_str("crm_token", "")


def write_crm_token(value):
    """Пишет токен CRM2."""
    _write_str("crm_token", value)


# ---------------------------------------------------------------------------
# ЛОГИ
# ---------------------------------------------------------------------------

def read_log_cleanup_enabled():
    """Читает флаг автоочистки логов."""
    return _read_bool("log_cleanup_enabled", False)


def write_log_cleanup_enabled(value):
    """Пишет флаг автоочистки логов."""
    _write_bool("log_cleanup_enabled", value)


def read_log_cleanup_days():
    """Читает количество дней хранения логов (0 = не очищать)."""
    val = _read_int("log_cleanup_days", 0)
    return max(0, val)


def write_log_cleanup_days(value):
    """Пишет количество дней хранения логов."""
    try:
        v = int(value)
        if v < 0:
            v = 0
    except Exception:
        v = 0
    _write_int("log_cleanup_days", v)