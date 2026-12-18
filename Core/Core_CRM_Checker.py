#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Core_CRM_Checker.py — модуль интеграции с CRM2 (прод).

API: Bearer-токен (без OAuth), база https://crm2.hostco.ru:1337,
пути — /api/external/...

Токен:
  1) аргумент конструктора (token=...)
  2) переменная окружения CRM_TOKEN
  3) Settings.ini (crm_token) — читает вызывающий код (GUI/Workers)

Статус «Готово к использованию» резолвится по имени из
/api/external/SparePartStatuses/All (fallback — GUID).
REF исключён (теперь состояние, не статус).
"""

import os
import urllib3
import requests

from Utils.Utils_Locale import tr, trf

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ---------------------------------------------------------------------------
# КОНФИГ
# ---------------------------------------------------------------------------

CRM_BASE_URL = "https://crm2.hostco.ru:1337"

STATUS_READY_ID = "6e9b5a99-a785-4dba-8d44-fe434f92e03a"  # fallback
STATUS_READY_NAME = "Готово к использованию"

TARGET_STATUS_NAMES = {STATUS_READY_NAME}

PAGE_SIZE = 100


class CRMChecker:
    """Класс для работы с API CRM2 (прод)."""

    def __init__(self, token=None):
        self.token = token or os.getenv("CRM_TOKEN", "")

        self.session = requests.Session()
        self.session.verify = False

        self._ready_status_id = STATUS_READY_ID
        self._statuses_loaded = False

    # ------------------------------------------------------------------
    # ЗАГОЛОВКИ / СТАТУСЫ
    # ------------------------------------------------------------------

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "Content-Type": "application/json;charset=UTF-8",
        }

    def _load_statuses(self):
        """Загружает справочник статусов, резолвит Ready по имени."""
        if self._statuses_loaded:
            return

        try:
            url = CRM_BASE_URL + "/api/external/SparePartStatuses/All"
            r = self.session.get(url, headers=self._headers(), timeout=10)
            if r.status_code == 200:
                statuses = r.json() or []
                for s in statuses:
                    if s.get("name") == STATUS_READY_NAME and s.get("id"):
                        self._ready_status_id = s["id"]
                        break
        except Exception:
            pass

        self._statuses_loaded = True

    # ------------------------------------------------------------------
    # ПУБЛИЧНЫЙ API
    # ------------------------------------------------------------------

    def check_connection(self) -> bool:
        """Проверяет доступность API (запрашивает список статусов)."""
        if not self.token:
            return False
        try:
            url = CRM_BASE_URL + "/api/external/SparePartStatuses/All"
            r = self.session.get(url, headers=self._headers(), timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def test_connection(self):
        """
        Диагностическая проверка для кнопки «Тест» в настройках.
        Возвращает (ok: bool, message: str).
        """
        if not self.token:
            return False, tr("crm_test_no_token")

        try:
            url = CRM_BASE_URL + "/api/external/SparePartStatuses/All"
            r = self.session.get(url, headers=self._headers(), timeout=10)
        except Exception as e:
            return False, trf("crm_test_request_failed", e=e)

        if r.status_code != 200:
            return False, trf("crm_test_http_error", code=r.status_code)

        try:
            statuses = r.json() or []
        except Exception:
            statuses = []

        ready_name = None
        for s in statuses:
            if s.get("id") == STATUS_READY_ID or s.get("name") == STATUS_READY_NAME:
                ready_name = s.get("name")
                break

        msg = trf(
            "crm_test_ok",
            token_len=len(self.token),
            status_count=len(statuses),
        )
        if ready_name:
            msg += " " + trf("crm_test_ready", name=ready_name)
        return True, msg

    def get_stock_qty(self, part_number: str) -> int:
        """
        Количество на складе со статусом 'Готово к использованию'
        по основному part_number (без аналогов).
        """
        if not part_number or not self.token:
            return 0
        try:
            return self._count_for_part_number(part_number)
        except Exception:
            return 0

    def get_stock_qty_with_analogs(self, part_number: str) -> int:
        """
        То же, но с учётом аналогов.
        """
        return self.get_stock_info(part_number)["total"]

    def get_stock_info(self, part_number: str):
        """
        Возвращает разбивку по складу:
          {
            "total": int,
            "base": int,
            "analogs": [{"part_number": str, "qty": int}, ...],
          }

        ВНИМАНИЕ: пока заглушка — ожидается эндпоинт CRM2 для получения
        записей по основному Part Number (аналог FilteredSpareParts,
        который на проде отдаёт 405). После появления — дописать
        _count_for_part_number.
        """
        result = {"total": 0, "base": 0, "analogs": []}
        if not part_number or not self.token:
            return result

        try:
            base_qty = self._count_for_part_number(part_number)
        except Exception:
            base_qty = 0

        result["base"] = base_qty
        result["total"] = base_qty

        for analog_pn in self._get_analog_part_numbers(part_number):
            try:
                aqty = self._count_for_part_number(analog_pn)
            except Exception:
                aqty = 0
            result["analogs"].append({"part_number": analog_pn, "qty": aqty})
            result["total"] += aqty

        return result

    # ------------------------------------------------------------------
    # ВНУТРЕННИЕ
    # ------------------------------------------------------------------

    def _count_for_part_number(self, part_number: str) -> int:
        """
        TODO: заменить на эндпоинт CRM2 для основного Part Number
        (аналог FilteredSpareParts). Пока возвращает 0.
        """
        # Пример будущей логики (когда появится эндпоинт):
        #
        # url = CRM_BASE_URL + "/api/external/SpareParts/<endpoint>"
        # payload = {"partNumber": part_number, "pageNumber": 1, "pageSize": PAGE_SIZE}
        # r = self.session.post(url, headers=self._headers(), json=payload, timeout=15)
        # ...
        # return sum(1 for p in items if p.get("sparePartStatusId") == self._ready_status_id)
        return 0

    def _get_analog_part_numbers(self, part_number: str):
        """
        Возвращает список уникальных Part Number явных аналогов
        (SpareParts/AnalogsByPartNumber/{pn}, data[] → partNumber).
        С пагинацией (pageNumber/pageSize).
        """
        result = []
        seen = set()

        self._load_statuses()

        page = 1
        while True:
            url = CRM_BASE_URL + f"/api/external/SpareParts/AnalogsByPartNumber/{part_number}"
            params = {"pageNumber": page, "pageSize": PAGE_SIZE}

            try:
                r = self.session.get(url, headers=self._headers(), params=params, timeout=15)
            except Exception:
                break

            if r.status_code != 200:
                break

            try:
                js = r.json()
            except Exception:
                break

            data = js.get("data") or []
            if not data:
                break

            for item in data:
                pn = item.get("partNumber")
                if pn and pn not in seen:
                    seen.add(pn)
                    result.append(pn)

            total = js.get("recordsFiltered") or js.get("recordsTotal") or 0
            if len(data) < PAGE_SIZE or (total and len(result) >= total):
                break

            page += 1

        return result