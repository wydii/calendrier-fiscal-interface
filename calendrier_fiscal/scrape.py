"""Téléchargement et parsing HTML du calendrier fiscal professionnel."""

from __future__ import annotations

import re
import time
from typing import Iterable

import httpx
from bs4 import BeautifulSoup

from calendrier_fiscal.models import FiscalEvent, FiscalMonth, FiscalYear

DEFAULT_BASE = "https://www.impots.gouv.fr"
CALENDAR_PATH = "/professionnel/calendrier-fiscal"


def _parse_day_from_heading(h3) -> int | None:
    for part in h3.stripped_strings:
        if part.isdigit():
            return int(part)
    m = re.search(r"\b(\d{1,2})\b", h3.get_text(" ", strip=True))
    if m:
        return int(m.group(1))
    return None


def month_page_url(year: int, month: int, base: str = DEFAULT_BASE) -> str:
    base = base.rstrip("/")
    return f"{base}{CALENDAR_PATH}/{year}-{month:02d}"


def parse_month_html(
    html: str,
    *,
    year: int,
    month: int,
    page_url: str,
) -> FiscalMonth:
    soup = BeautifulSoup(html, "html.parser")
    title_el = soup.select_one("#mois_calendrier")
    label = title_el.get_text(strip=True) if title_el else f"{month:02d}/{year}"

    container = soup.select_one("#calendrier_items")
    if container is None:
        return FiscalMonth(
            year=year,
            month=month,
            label=label,
            page_url=page_url,
            events=[],
        )

    events: list[FiscalEvent] = []
    current_day: int | None = None

    for block in container.children:
        if getattr(block, "name", None) is None:
            continue
        classes = block.get("class") or []
        if "fr-col-lg-9" in classes:
            if current_day is None:
                continue
            for card in block.select(".fr-card"):
                title_node = card.select_one(".fr-card__title")
                desc_node = card.select_one(".fr-card__desc")
                badge_node = card.select_one(".fr-badge")
                t = title_node.get_text(" ", strip=True) if title_node else ""
                if not t:
                    continue
                desc = ""
                if desc_node:
                    desc = desc_node.get_text("\n", strip=True)
                segment = badge_node.get_text(strip=True) if badge_node else "professionnel"
                events.append(
                    FiscalEvent(
                        year=year,
                        month=month,
                        start_day=current_day,
                        title=t,
                        description=desc,
                        segment=segment,
                        source_url=page_url,
                    )
                )
            continue

        h3 = block.select_one(".title-left h3") or block.select_one("h3")
        if h3 is None:
            continue
        day = _parse_day_from_heading(h3)
        if day is None:
            continue
        current_day = day

    return FiscalMonth(
        year=year,
        month=month,
        label=label,
        page_url=page_url,
        events=events,
    )


def fetch_month(
    client: httpx.Client,
    year: int,
    month: int,
    *,
    base: str = DEFAULT_BASE,
) -> FiscalMonth:
    url = month_page_url(year, month, base=base)
    r = client.get(url, follow_redirects=True)
    r.raise_for_status()
    return parse_month_html(r.text, year=year, month=month, page_url=str(r.url))


def fetch_year(
    client: httpx.Client,
    year: int,
    *,
    base: str = DEFAULT_BASE,
    months: Iterable[int] | None = None,
    delay_s: float = 0.0,
) -> FiscalYear:
    rng = list(months) if months is not None else list(range(1, 13))
    out: list[FiscalMonth] = []
    for i, m in enumerate(rng):
        if not 1 <= int(m) <= 12:
            raise ValueError(f"Mois invalide: {m}")
        if delay_s > 0 and i > 0:
            time.sleep(delay_s)
        out.append(fetch_month(client, year, int(m), base=base))
    return FiscalYear(year=year, months=out)
