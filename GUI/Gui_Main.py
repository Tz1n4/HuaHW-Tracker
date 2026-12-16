#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI_Main.py — запуск GUI-приложения.
"""

import os
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_SCRIPT_DIR)

if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QSettings

from GUI.GUI_App import HuaHWTrackerGUI
from Utils.Utils_Locale import set_language, DEFAULT_LANGUAGE

_SETTINGS_PATH = os.path.join(_PROJECT_ROOT, "Settings.ini")


def gui_main():
    """Запускает GUI. Возвращает код выхода QApplication."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    lang = DEFAULT_LANGUAGE
    try:
        s = QSettings(_SETTINGS_PATH, QSettings.Format.IniFormat)
        lang = s.value("General/language", DEFAULT_LANGUAGE, type=str)
        s.sync()
        del s
    except Exception:
        pass

    set_language(lang)

    window = HuaHWTrackerGUI()
    window.show()

    app.aboutToQuit.connect(window.save_settings_on_quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(gui_main())