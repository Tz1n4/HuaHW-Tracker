#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Utils_Logger.py — простой файловый логгер для UniHW-Parser.

Формат строки:
    [YYYY-MM-DD HH:MM:SS]: [mode][LEVEL] message

mode:   "GUI" / "Console"
LEVEL:  INFO / WARN / ERROR

Файл:   Logs/UniHW_YYYYMMDD_HHMMSS.log
При старте — опциональная автоочистка старых логов (по mtime).
"""

import os
import shutil
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR = os.path.join(BASE_DIR, "Logs")

_log_path = None
_log_mode = "GUI"
_log_enabled = False


# ---------------------------------------------------------------------------
# ИНИЦИАЛИЗАЦИЯ / ЗАКРЫТИЕ
# ---------------------------------------------------------------------------

def init_log(mode="GUI", cleanup_days=0):
    """
    Создаёт новый лог-файл на сессию.
    :param mode: "GUI" / "Console"
    :param cleanup_days: если > 0 — удалить логи старше N дней (по mtime).
    """
    global _log_path, _log_mode, _log_enabled

    _log_mode = mode or "GUI"
    _log_enabled = True

    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
    except Exception:
        _log_enabled = False
        return None

    if cleanup_days and cleanup_days > 0:
        cleanup_old_logs(cleanup_days)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    _log_path = os.path.join(LOGS_DIR, f"UniHW_{ts}.log")

    try:
        with open(_log_path, "a", encoding="utf-8") as f:
            f.write("")
    except Exception:
        _log_enabled = False
        _log_path = None

    return _log_path


def close_log():
    """Завершает логирование (файл не держим открытым — закрывать нечего)."""
    global _log_enabled
    _log_enabled = False


def get_log_path():
    return _log_path


def get_logs_dir():
    return LOGS_DIR


# ---------------------------------------------------------------------------
# ЗАПИСЬ
# ---------------------------------------------------------------------------

def log(level, message):
    """Пишет строку в лог. level: INFO / WARN / ERROR."""
    if not _log_enabled or not _log_path:
        return

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}]: [{_log_mode}][{level}] {message}\n"

    try:
        with open(_log_path, "a", encoding="utf-8") as f:
            f.write(line)
            f.flush()
    except Exception:
        pass


def info(message):
    log("INFO", message)


def warn(message):
    log("WARN", message)


def error(message):
    log("ERROR", message)


# ---------------------------------------------------------------------------
# ОБСЛУЖИВАНИЕ КАТАЛОГА
# ---------------------------------------------------------------------------

def open_logs_folder():
    """Открывает каталог Logs в системном просмотрщике."""
    from Utils.Utils_System import open_in_system
    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
    except Exception:
        pass
    return open_in_system(LOGS_DIR)


def clear_logs_folder():
    """Полностью очищает каталог Logs."""
    try:
        if os.path.isdir(LOGS_DIR):
            for name in os.listdir(LOGS_DIR):
                p = os.path.join(LOGS_DIR, name)
                if os.path.isfile(p):
                    os.remove(p)
                elif os.path.isdir(p):
                    shutil.rmtree(p, ignore_errors=True)
        return True
    except Exception:
        return False


def cleanup_old_logs(days):
    """Удаляет файлы в Logs старше N дней (по mtime)."""
    if not days or days <= 0:
        return 0

    if not os.path.isdir(LOGS_DIR):
        return 0

    now = datetime.now().timestamp()
    threshold = days * 24 * 3600
    removed = 0

    try:
        for name in os.listdir(LOGS_DIR):
            p = os.path.join(LOGS_DIR, name)
            if not os.path.isfile(p):
                continue
            try:
                mtime = os.path.getmtime(p)
                if now - mtime > threshold:
                    os.remove(p)
                    removed += 1
            except Exception:
                pass
    except Exception:
        pass

    return removed