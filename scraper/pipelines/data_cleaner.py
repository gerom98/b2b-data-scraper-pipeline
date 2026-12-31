from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

import pandas as pd


class DataCleaner:
    def process(self, raw_data: Iterable[Mapping[str, Any] | Any] | pd.DataFrame | None) -> list[dict]:
        if raw_data is None:
            return []
        if isinstance(raw_data, pd.DataFrame):
            rows = raw_data.to_dict("records")
        elif isinstance(raw_data, Mapping):
            rows = [raw_data]
        else:
            rows = list(raw_data)

        cleaned: list[dict] = []
        seen: set[str] = set()
        for row in rows:
            if isinstance(row, pd.Series):
                row = row.to_dict()
            if not isinstance(row, Mapping):
                continue

            record = {str(key).strip(): value for key, value in row.items()}
            normalized = {
                "company_name": self._clean_text(
                    record.get("company_name")
                    or record.get("company")
                    or record.get("name")
                    or record.get("title")
                ),
                "email": self.clean_email(record.get("email")),
                "phone": self.clean_phone(record.get("phone") or record.get("telephone")),
                "website": self.clean_url(record.get("website") or record.get("url")),
                "address": self._clean_text(record.get("address")),
                "description": self._clean_text(record.get("description")),
                "source_url": self.clean_url(record.get("source_url")),
            }
            if not normalized["company_name"] and not normalized["email"] and not normalized["website"]:
                continue

            identity = normalized["email"] or normalized["website"] or normalized["company_name"].lower()
            if identity in seen:
                continue
            seen.add(identity)
            cleaned.append(normalized)
        return cleaned

    def clean(self, raw_data):
        return self.process(raw_data)

    def clean_leads(self, raw_data):
        return self.process(raw_data)

    def normalize_email(self, value: Any) -> str:
        return self.clean_email(value)

    def normalize_phone(self, value: Any) -> str:
        return self.clean_phone(value)

    def normalize_url(self, value: Any) -> str:
        return self.clean_url(value)

    def clean_email(self, value: Any) -> str:
        email = self._clean_text(value).lower()
        return email if re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9.-]+\.[a-z]{2,}", email) else ""

    def clean_phone(self, value: Any) -> str:
        phone = self._clean_text(value)
        if not phone:
            return ""
        plus = "+" if phone.strip().startswith("+") else ""
        digits = re.sub(r"\D", "", phone)
        return f"{plus}{digits}" if digits else ""

    def clean_url(self, value: Any) -> str:
        url = self._clean_text(value)
        if not url:
            return ""
        if not re.match(r"^https?://", url, re.I):
            url = f"https://{url}"
        if not re.match(r"^https?://[^/\s]+\.[^/\s]+", url, re.I):
            return ""
        return url.rstrip("/")

    def _clean_text(self, value: Any) -> str:
        if value is None:
            return ""
        text = re.sub(r"\s+", " ", str(value)).strip()
        return text