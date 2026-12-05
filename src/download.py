"""Download the latest Stats SA Quarterly Labour Force Survey (QLFS) trends workbook.

Stats SA names the file after the latest quarter (e.g. 'QLFS Trends 2008-2026Q3.xlsx'),
so we start from the current quarter and work backwards until a file exists.
"""
from __future__ import annotations

import logging
from datetime import date
from pathlib import Path
from urllib.parse import quote

import requests

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
URL = "https://www.statssa.gov.za/publications/P0211/" + "QLFS Trends 2008-{y}Q{q}.xlsx"


def candidate_quarters(n: int = 6) -> list[tuple[int, int]]:
    y, q = date.today().year, (date.today().month - 1) // 3 + 1
    out = []
    for _ in range(n):
        out.append((y, q))
        q -= 1
        if q == 0:
            y, q = y - 1, 4
    return out


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    RAW.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "sa-youth-unemployment (portfolio project)"
    for y, q in candidate_quarters():
        url = URL.format(y=y, q=q).replace(" ", "%20")
        r = s.get(url, timeout=120)
        if r.status_code == 200 and r.content[:2] == b"PK":
            for old in RAW.glob("QLFS_trends_*.xlsx"):
                old.unlink()
            (RAW / f"QLFS_trends_{y}Q{q}.xlsx").write_bytes(r.content)
            (RAW / "release.txt").write_text(f"{y}Q{q}\n")
            log.info("Downloaded QLFS trends to %sQ%s (%s bytes)", y, q, len(r.content))
            return
        log.info("No QLFS trends file for %sQ%s (HTTP %s)", y, q, r.status_code)
    raise RuntimeError("No QLFS trends workbook found for the last 6 quarters")


if __name__ == "__main__":
    main()
