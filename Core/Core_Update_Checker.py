#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Core_Update_Checker.py — проверка наличия новой версии по GitHub Releases.

Использует GitHub API:
  GET https://api.github.com/repos/Tz1n4/UniHW-Parser/releases/latest

Сравнивает tag_name последнего релиза с локальной версией (PARSER_VERSION).
Ошибки сети не бросает — возвращает в поле "error".
"""

import re
import urllib3
import requests

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

GITHUB_LATEST_URL = "https://api.github.com/repos/Tz1n4/UniHW-Parser/releases/latest"


def _parse_version(v: str):
    """'v1.1.0' / '1.1.0' → (1, 1, 0). Если не распознано — None."""
    if not v:
        return None
    v = str(v).strip().lstrip("vV")
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)", v)
    if not m:
        return None
    return tuple(int(x) for x in m.groups())


def check_for_update(current_version: str, timeout: int = 5) -> dict:
    """
    Проверяет наличие новой версии по последнему релизу на GitHub.

    Возвращает dict:
      {
        "available": bool,
        "latest":    str,   # tag_name последнего релиза (как есть)
        "url":       str,   # html_url релиза
        "error":     str,   # пусто, если успех
      }
    """
    result = {"available": False, "latest": "", "url": "", "error": ""}

    try:
        r = requests.get(
            GITHUB_LATEST_URL,
            timeout=timeout,
            verify=False,
            headers={"Accept": "application/vnd.github+json"},
        )
        if r.status_code == 404:
            result["error"] = "Релизы не найдены (404)"
            return result
        if r.status_code != 200:
            result["error"] = f"GitHub API: HTTP {r.status_code}"
            return result

        data = r.json()
    except Exception as e:
        result["error"] = str(e)
        return result

    latest_tag = data.get("tag_name", "") or ""
    result["latest"] = latest_tag
    result["url"] = data.get("html_url", "") or ""

    cur = _parse_version(current_version)
    lat = _parse_version(latest_tag)

    if cur and lat and lat > cur:
        result["available"] = True

    return result