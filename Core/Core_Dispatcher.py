#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Core_Dispatcher.py — диспетчер парсеров.

Читает файл лога, определяет версию (через Core_System_Info),
выбирает парсер по вендору/версии из Core_Aggregator и запускает разбор.
"""

import os

from Core.Core_Aggregator import parse_system_info, PARSERS


class HuaweiStorageParser:
    """Диспетчер парсеров Huawei Storage."""

    def __init__(self):
        self.version = "Unknown"
        self.vendor = "huawei"
        self.sys_info = {}

    def parse_file(self, file_path, progress_callback=None):
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Log file not found: {file_path}")

        if progress_callback:
            progress_callback("Reading file...", 5)

        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        return self.parse_content(content, progress_callback=progress_callback)

    def parse_content(self, content, progress_callback=None):
        if progress_callback:
            progress_callback("Parsing system info...", 10)

        self.sys_info = parse_system_info(content)
        self.version = self.sys_info.get("version", "Unknown")
        self.vendor = self.sys_info.get("vendor", "huawei")

        vendor_parsers = PARSERS.get(self.vendor)
        if not vendor_parsers:
            raise ValueError(f"Unsupported vendor: '{self.vendor}'")

        if self.version not in vendor_parsers:
            raise ValueError(
                f"Unsupported system version: '{self.version}' for vendor '{self.vendor}'. "
                f"Supported: {list(vendor_parsers.keys())}"
            )

        parser_cls = vendor_parsers[self.version]
        parser = parser_cls(content, self.sys_info)
        components = parser.parse_all(progress_callback=progress_callback)

        return self.sys_info, components