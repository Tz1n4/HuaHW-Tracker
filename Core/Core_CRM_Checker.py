#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Core_CRM_Checker.py — модуль интеграции с CRM2 (поиск остатков).

API: OAuth2 client_credentials (auth.hostco.ru/connect/token),
запросы с Bearer-токеном + заголовок X-Hostco-User.

Креды:
  1) аргументы конструктора (client_secret, user_login)
  2) переменные окружения CRM_CLIENT_SECRET / CRM_USER_LOGIN
"""

import os
import time
import urllib3
import requests

from Utils.Utils_Locale import tr, trf

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ---------------------------------------------------------------------------
# КОНФИГ
# ---------------------------------------------------------------------------

AUTH_URL = "https://auth.hostco.ru/connect/token"
CLIENT_ID = "spare_parts_integration"
SCOPE = "crm_api"
CRM_BASE_URL = "https://crm2-develop.hostco.ru:1337/"

# GUID статусов из CRM2 (подтверждены по /api/SparePartStatuses/All)
STATUS_READY_ID = "6e9b5a99-a785-4dba-8d44-fe434f92e03a"  # Готово к использованию
STATUS_REF_ID   = "b5d278cb-9875-499a-b732-1d8328fb04ff"  # REF

TARGET_STATUSES = {STATUS_READY_ID, STATUS_REF_ID}


class CRMChecker:
    """Класс для работы с API CRM2."""

    def __init__(self, client_secret=None, user_login=None):
        self.client_secret = client_secret or os.getenv("CRM_CLIENT_SECRET", "")
        self.user_login = user_login or os.getenv("CRM_USER_LOGIN", "")

        self.session = requests.Session()
        self.session.verify = False

        self._token = None
        self._token_expires_at = 0

    # ------------------------------------------------------------------
    # ТОКЕН
    # ------------------------------------------------------------------

    def _ensure_token(self):
        """Возвращает действующий access_token, при необходимости обновляет."""
        now = time.time()
        if self._token and now < self._token_expires_at - 60:
            return self._token

        if not self.client_secret:
            raise RuntimeError(tr("crm_test_no_secret"))

        r = self.session.post(
            AUTH_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": CLIENT_ID,
                "client_secret": self.client_secret,
                "scope": SCOPE,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
        if r.status_code != 200:
            raise RuntimeError(
                trf("crm_test_auth_failed", e=f"HTTP {r.status_code}: {r.text[:300]}")
            )

        js = r.json()
        token = js.get("access_token")
        if not token:
            raise RuntimeError(trf("crm_test_auth_failed", e="no access_token"))

        expires_in = js.get("expires_in", 3600)
        self._token = token
        self._token_expires_at = now + int(expires_in)
        return token

    def _headers(self):
        token = self._ensure_token()
        return {
            "Authorization": f"Bearer {token}",
            "X-Hostco-User": f"HOSTCO\\{self.user_login}",
            "Accept": "application/json",
            "Content-Type": "application/json;charset=UTF-8",
        }

    # ------------------------------------------------------------------
    # ПУБЛИЧНЫЙ API
    # ------------------------------------------------------------------

    def check_connection(self) -> bool:
        """Проверяет доступность API (запрашивает список статусов)."""
        if not self.client_secret:
            return False
        try:
            url = CRM_BASE_URL + "api/SparePartStatuses/All"
            r = self.session.get(url, headers=self._headers(), timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def test_connection(self):
        """
        Диагностическая проверка для кнопки «Тест» в настройках.
        Возвращает (ok: bool, message: str).
        """
        if not self.client_secret:
            return False, tr("crm_test_no_secret")
        if not self.user_login:
            return False, tr("crm_test_no_login")

        try:
            token = self._ensure_token()
        except Exception as e:
            return False, trf("crm_test_auth_failed", e=e)

        try:
            url = CRM_BASE_URL + "api/SparePartStatuses/All"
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
        ref_name = None
        for s in statuses:
            if s.get("id") == STATUS_READY_ID:
                ready_name = s.get("name")
            elif s.get("id") == STATUS_REF_ID:
                ref_name = s.get("name")

        msg = trf(
            "crm_test_ok",
            token_len=len(token),
            status_count=len(statuses),
        )
        if ready_name:
            msg += " " + trf("crm_test_ready", name=ready_name)
        if ref_name:
            msg += ", " + trf("crm_test_ref", name=ref_name)
        return True, msg

    def get_stock_qty(self, part_number: str) -> int:
        """
        Количество на складе со статусами 'Готово к использованию' + 'REF'
        по основному part_number (без аналогов).
        """
        if not part_number or not self.client_secret or not self.user_login:
            return 0
        try:
            return self._count_for_part_number(part_number)
        except Exception:
            return 0

    def get_stock_qty_with_analogs(self, part_number: str) -> int:
        """
        То же, но с учётом аналогов (SparePartAnalogs/ByPartNumber).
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
        """
        result = {"total": 0, "base": 0, "analogs": []}
        if not part_number or not self.client_secret or not self.user_login:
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
        url = CRM_BASE_URL + "api/SpareParts/FilteredSpareParts"
        payload = {
            "sparePartPartNumberFilter": part_number,
            "pageNumber": 1,
            "pageSize": 100,
        }
        r = self.session.post(
            url, headers=self._headers(), json=payload, timeout=15
        )
        if r.status_code != 200:
            raise RuntimeError(
                f"FilteredSpareParts({part_number}) HTTP {r.status_code}"
            )

        js = r.json()
        spare_parts = js.get("spareParts", []) or []

        return sum(
            1 for p in spare_parts
            if p.get("sparePartStatusId") in TARGET_STATUSES
        )

    def _get_analog_part_numbers(self, part_number: str):
        """Возвращает список уникальных toPartNumber из аналогов."""
        url = CRM_BASE_URL + f"api/SparePartAnalogs/ByPartNumber/{part_number}"
        try:
            r = self.session.get(url, headers=self._headers(), timeout=15)
        except Exception:
            return []

        if r.status_code != 200:
            return []

        try:
            js = r.json()
        except Exception:
            return []

        result = []
        seen = set()
        for a in (js.get("analogs") or []):
            to_pn = a.get("toPartNumber")
            if to_pn and to_pn not in seen:
                seen.add(to_pn)
                result.append(to_pn)
        return result