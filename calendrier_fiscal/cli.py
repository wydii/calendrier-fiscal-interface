"""CLI : extraction annuelle vers CSV."""

from __future__ import annotations

import argparse
import csv
import sys
from typing import TextIO

import httpx

from calendrier_fiscal.models import FiscalEvent
from calendrier_fiscal.scrape import DEFAULT_BASE, fetch_year


def _write_csv(
    events: list[FiscalEvent],
    f: TextIO,
    *,
    include_source_url: bool = True,
) -> None:
    fieldnames = [
        "year",
        "month",
        "start_day",
        "title",
        "description",
        "segment",
    ]
    if include_source_url:
        fieldnames.append("source_url")
    w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
    w.writeheader()
    exclude = {"source_url"} if not include_source_url else set()
    for ev in events:
        w.writerow(ev.model_dump(exclude=exclude))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Exporte le calendrier fiscal professionnel (impots.gouv.fr) en CSV pour une année."
    )
    p.add_argument(
        "--year",
        type=int,
        required=True,
        help="Année civile (ex. 2026).",
    )
    p.add_argument(
        "-o",
        "--output",
        type=str,
        default="-",
        help="Fichier CSV de sortie (défaut : stdout).",
    )
    p.add_argument(
        "--base-url",
        type=str,
        default=DEFAULT_BASE,
        help=f"Origine du site (défaut : {DEFAULT_BASE}).",
    )
    p.add_argument(
        "--delay",
        type=float,
        default=0.0,
        help="Pause en secondes entre deux requêtes HTTP (défaut : 0).",
    )
    p.add_argument(
        "--no-source-url",
        action="store_true",
        help="N'inclut pas la colonne source_url (URL de la page mensuelle) dans le CSV.",
    )
    args = p.parse_args(argv)

    headers = {"User-Agent": "calendrier-fiscal-interface/0.1 (+https://www.impots.gouv.fr)"}

    with httpx.Client(headers=headers, timeout=30.0) as client:
        fy = fetch_year(
            client,
            args.year,
            base=args.base_url,
            delay_s=args.delay,
        )
        events_flat = fy.all_events()

    out_path = args.output
    csv_kw = {"include_source_url": not args.no_source_url}
    if out_path == "-":
        _write_csv(events_flat, sys.stdout, **csv_kw)
        return 0

    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        _write_csv(events_flat, f, **csv_kw)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
