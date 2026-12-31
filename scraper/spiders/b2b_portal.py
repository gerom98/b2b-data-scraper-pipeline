from __future__ import annotations

import asyncio
import json
import re
from typing import Iterable, Mapping, Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


class B2BPortalSpider:
    def __init__(
        self,
        urls: Optional[Iterable[str] | str] = None,
        *,
        timeout: int = 20,
        headers: Optional[Mapping[str, str]] = None,
        session: Optional[requests.Session] = None,
        base_url: Optional[str] = None,
    ) -> None:
        if urls is None:
            urls = base_url
        if isinstance(urls, str):
            urls = [urls]
        self.urls = list(urls or [])
        self.timeout = timeout
        self.headers = {
            "User-Agent": "B2B-Data-Scraper/1.0 (+https://example.invalid)",
            **(headers or {}),
        }
        self.session = session

    async def scrape(self, urls: Optional[Iterable[str] | str] = None) -> list[dict]:
        targets = urls if urls is not None else self.urls
        if isinstance(targets, str):
            targets = [targets]
        targets = [str(url).strip() for url in (targets or []) if str(url).strip()]

        if not targets:
            return []

        pages = await asyncio.gather(
            *(asyncio.to_thread(self._fetch_and_parse, url) for url in targets),
            return_exceptions=True,
        )

        records: list[dict] = []
        for result in pages:
            if isinstance(result, Exception):
                continue
            records.extend(result)
        return records

    def _fetch_and_parse(self, url: str) -> list[dict]:
        if self.session is not None:
            response = self.session.get(url, headers=self.headers, timeout=self.timeout)
        else:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
        response.raise_for_status()
        return self.parse(response.text, url)

    def parse_html(self, html: str, source_url: str = "") -> list[dict]:
        return self.parse(html, source_url)

    def parse(self, html: str, source_url: str = "") -> list[dict]:
        soup = BeautifulSoup(html or "", "html.parser")
        records = self._parse_json_ld(soup, source_url)
        if records:
            return records

        cards = soup.select(
            "[itemtype*='Organization'], "
            "[itemtype*='LocalBusiness'], "
            ".company-card, .company, .b2b-company, "
            ".lead-card, .listing, .supplier, article"
        )
        seen = set()
        for card in cards:
            record = self._parse_card(card, source_url)
            key = tuple(record.get(field) or "" for field in ("company_name", "email", "website"))
            if key != ("", "", "") and key not in seen:
                seen.add(key)
                records.append(record)
        return records

    def _parse_json_ld(self, soup: BeautifulSoup, source_url: str) -> list[dict]:
        records: list[dict] = []
        organization_types = {"Organization", "LocalBusiness", "Corporation"}

        for script in soup.select('script[type="application/ld+json"]'):
            try:
                payload = json.loads(script.get_text(strip=True) or "{}")
            except (json.JSONDecodeError, TypeError):
                continue

            items = payload if isinstance(payload, list) else payload.get("@graph", [payload])
            if not isinstance(items, list):
                items = [items]
            for item in items:
                if not isinstance(item, dict):
                    continue
                item_type = item.get("@type", "")
                types = item_type if isinstance(item_type, list) else [item_type]
                if not any(str(value).split("/")[-1] in organization_types for value in types):
                    continue

                address = item.get("address")
                if isinstance(address, dict):
                    address = ", ".join(
                        str(address.get(field, "")).strip()
                        for field in ("streetAddress", "postalCode", "addressLocality", "addressCountry")
                        if address.get(field)
                    )

                records.append({
                    "company_name": item.get("name") or "",
                    "email": item.get("email") or "",
                    "phone": item.get("telephone") or "",
                    "website": item.get("url") or "",
                    "address": address or "",
                    "description": item.get("description") or "",
                    "source_url": source_url,
                })
        return records

    def _parse_card(self, card, source_url: str) -> dict:
        def text(selector: str) -> str:
            element = card.select_one(selector)
            return element.get_text(" ", strip=True) if element else ""

        name = (
            text("[itemprop='name']")
            or text(".company-name")
            or text(".name")
            or text("h1")
            or text("h2")
            or text("h3")
        )

        email = ""
        email_element = card.select_one("[itemprop='email'], a[href^='mailto:'], .email")
        if email_element:
            email = email_element.get("href", "").replace("mailto:", "")
            if not email:
                email = email_element.get_text(" ", strip=True)
        if not email:
            match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", card.get_text(" ", strip=True))
            email = match.group(0) if match else ""

        phone = text("[itemprop='telephone'], .phone, .telephone")
        if not phone:
            phone_element = card.select_one("a[href^='tel:']")
            if phone_element:
                phone = phone_element.get("href", "").replace("tel:", "")
        if not phone:
            match = re.search(r"(?:\+\d[\d\s().-]{7,}\d)", card.get_text(" ", strip=True))
            phone = match.group(0).strip() if match else ""

        website = ""
        website_element = card.select_one("[itemprop='url'], a.website, a.company-url")
        if website_element:
            website = website_element.get("href") or ""
        if not website:
            for link in card.select("a[href]"):
                href = link.get("href", "")
                parsed = urlparse(urljoin(source_url, href))
                if parsed.scheme in ("http", "https") and parsed.netloc:
                    if not source_url or parsed.netloc != urlparse(source_url).netloc:
                        website = parsed.geturl()
                        break

        address = text("[itemprop='address'], .address")
        description = text("[itemprop='description'], .description, .summary")

        return {
            "company_name": name,
            "email": email,
            "phone": phone,
            "website": website,
            "address": address,
            "description": description,
            "source_url": source_url,
        }