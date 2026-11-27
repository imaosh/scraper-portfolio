#!/usr/bin/env python3
"""
Catalog Scraper — books.toscrape.com
=====================================

A production-shaped paginated crawler that:
  * follows the "next page" link instead of guessing page numbers
  * enriches every listing with fields only available on the detail page
  * rate-limits itself, retries with exponential backoff, rotates User-Agent
  * resumes from a checkpoint if it is interrupted
  * exports CSV / JSON / Excel

Usage
-----
    python3 scraper.py                          # 2 pages, all formats
    python3 scraper.py --pages 5 --delay 0.2
    python3 scraper.py --pages 0               # whole site (50 pages)
    python3 scraper.py --formats csv

Author: <your name>
License: MIT
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import random
import re
import sys
import time
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://books.toscrape.com"
START_URL = f"{BASE_URL}/catalogue/page-1.html"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) "
    "Gecko/20100101 Firefox/125.0",
]

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

log = logging.getLogger("catalog")


# --------------------------------------------------------------------------- #
# HTTP layer
# --------------------------------------------------------------------------- #
class HttpClient:
    """Session wrapper: shared pool, retries, backoff and politeness delay."""

    def __init__(self, delay: float = 0.5, timeout: float = 20.0, retries: int = 3):
        self.delay = delay
        self.timeout = timeout
        self.requests_made = 0
        self._last_call = 0.0

        retry = Retry(
            total=retries,
            connect=retries,
            read=retries,
            backoff_factor=0.8,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )
        self.session = requests.Session()
        adapter = HTTPAdapter(
            max_retries=retry, pool_connections=16, pool_maxsize=16
        )
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)
        self.session.headers.update(
            {
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-GB,en;q=0.9",
            }
        )

    def get_soup(self, url: str) -> BeautifulSoup | None:
        """GET a URL and return parsed HTML, or None on failure."""
        # ---- politeness: never hammer the server ----
        gap = self.delay - (time.monotonic() - self._last_call)
        if gap > 0:
            time.sleep(gap)

        self.session.headers["User-Agent"] = random.choice(USER_AGENTS)
        try:
            resp = self.session.get(url, timeout=self.timeout)
            self.requests_made += 1
            resp.raise_for_status()
            # books.toscrape.com serves UTF-8 but omits it from the header,
            # which makes requests fall back to ISO-8859-1 and mangle the £ sign.
            resp.encoding = "utf-8"
            return BeautifulSoup(resp.text, "lxml")
        except requests.RequestException as exc:
            log.warning("GET failed %s (%s)", url, exc)
            return None
        finally:
            self._last_call = time.monotonic()


# --------------------------------------------------------------------------- #
# Data model
# --------------------------------------------------------------------------- #
@dataclass
class Book:
    title: str
    price_gbp: float | None
    availability: str
    rating: int | None
    category: str
    upc: str
    reviews: int | None
    description: str
    product_url: str
    image_url: str
    scraped_at: str

    @classmethod
    def columns(cls) -> list[str]:
        return [f.name for f in fields(cls)]


# --------------------------------------------------------------------------- #
# Parsing
# --------------------------------------------------------------------------- #
def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)) if node else ""


def _parse_price(raw: str) -> float | None:
    match = re.search(r"([\d.]+)", raw or "")
    return float(match.group(1)) if match else None


def parse_listing(soup: BeautifulSoup, page_url: str) -> Iterator[dict]:
    """Yield one partial record per <article class="product_pod">."""
    for pod in soup.select("article.product_pod"):
        link = pod.select_one("h3 a")
        if not link:
            continue

        rating_classes = pod.select_one("p.star-rating")["class"]
        rating_key = next((c for c in rating_classes if c in RATING_MAP), None)

        img = pod.select_one("img")
        image_src = img["src"] if img else ""

        yield {
            "title": link.get("title") or _text(link),
            "price_gbp": _parse_price(_text(pod.select_one("p.price_color"))),
            "availability": _text(pod.select_one("p.instock.availability")),
            "rating": RATING_MAP.get(rating_key),
            "product_url": urljoin(page_url, link["href"]),
            "image_url": urljoin(page_url, image_src),
        }


def parse_detail(soup: BeautifulSoup) -> dict:
    """Fields that only exist on the individual product page."""
    detail: dict = {"category": "", "upc": "", "reviews": None, "description": ""}

    # Breadcrumb is: Home > Books > <Category> > <Title, which has no link>.
    # The last anchor is therefore the category.
    crumbs = soup.select("ul.breadcrumb li a")
    if len(crumbs) >= 3:
        detail["category"] = _text(crumbs[-1])

    table = soup.select_one("table.table-striped")
    if table:
        for row in table.select("tr"):
            key, val = row.select_one("th"), row.select_one("td")
            if not key or not val:
                continue
            label = _text(key).lower()
            if label == "upc":
                detail["upc"] = _text(val)
            elif label == "number of reviews":
                detail["reviews"] = int(_text(val) or 0)

    desc_header = soup.select_one("#product_description")
    if desc_header:
        para = desc_header.find_next_sibling("p")
        detail["description"] = _text(para)

    return detail


# --------------------------------------------------------------------------- #
# Checkpointing
# --------------------------------------------------------------------------- #
class Checkpoint:
    """Remembers visited product URLs so an interrupted run can resume."""

    def __init__(self, path: Path):
        self.path = path
        self.seen: set[str] = set()
        if path.exists():
            try:
                self.seen = set(json.loads(path.read_text("utf-8")))
                log.info("resuming with %d products already collected", len(self.seen))
            except (json.JSONDecodeError, OSError):
                self.seen = set()

    def add(self, url: str) -> None:
        self.seen.add(url)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(sorted(self.seen), indent=1), "utf-8")


# --------------------------------------------------------------------------- #
# Crawl
# --------------------------------------------------------------------------- #
def crawl(max_pages: int, delay: float, state: Checkpoint) -> list[Book]:
    client = HttpClient(delay=delay)
    books: list[Book] = []
    url: str | None = START_URL
    page_no = 0

    while url and (max_pages == 0 or page_no < max_pages):
        page_no += 1
        log.info("page %d -> %s", page_no, url)
        soup = client.get_soup(url)
        if soup is None:
            break

        for item in parse_listing(soup, url):
            if item["product_url"] in state.seen:
                continue

            result = Book(
                title=item["title"],
                price_gbp=item["price_gbp"],
                availability=item["availability"],
                rating=item["rating"],
                category="",
                upc="",
                reviews=None,
                description="",
                product_url=item["product_url"],
                image_url=item["image_url"],
                scraped_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            )

            detail_soup = client.get_soup(item["product_url"])
            if detail_soup is not None:
                for key, value in parse_detail(detail_soup).items():
                    setattr(result, key, value)

            books.append(result)
            state.add(item["product_url"])
            log.info("  [%d] %s", len(books), result.title)

        nxt = soup.select_one("li.next a")
        url = urljoin(url, nxt["href"]) if nxt else None

    state.save()
    log.info("done: %d products, %d HTTP requests", len(books), client.requests_made)
    return books


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #
def export(books: list[Book], out_dir: Path, formats: set[str]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = [asdict(b) for b in books]
    cols = Book.columns()
    stamp = datetime.now().strftime("%Y%m%d_%H%M")

    if not rows:
        log.warning("nothing to export")
        return

    if "csv" in formats:
        path = out_dir / f"catalog_{stamp}.csv"
        with path.open("w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.DictWriter(fh, fieldnames=cols)
            writer.writeheader()
            writer.writerows(rows)
        log.info("wrote %s", path)

    if "json" in formats:
        path = out_dir / f"catalog_{stamp}.json"
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), "utf-8")
        log.info("wrote %s", path)

    if "xlsx" in formats:
        try:
            import pandas as pd

            path = out_dir / f"catalog_{stamp}.xlsx"
            df = pd.DataFrame(rows, columns=cols)
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name="products")
                sheet = writer.sheets["products"]
                widths = {
                    "title": 55, "description": 60, "product_url": 60,
                    "image_url": 55, "availability": 22, "category": 16,
                    "scraped_at": 22, "upc": 18,
                }
                for idx, col in enumerate(cols, start=1):
                    sheet.column_dimensions[
                        sheet.cell(row=1, column=idx).column_letter
                    ].width = widths.get(col, 12)
                sheet.freeze_panes = "A2"
            log.info("wrote %s", path)
        except ImportError:
            log.warning("pandas/openpyxl missing, skipped xlsx")


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Books catalogue scraper")
    parser.add_argument("--pages", type=int, default=2,
                        help="pages to crawl, 0 = all (default: 2)")
    parser.add_argument("--delay", type=float, default=0.4,
                        help="minimum seconds between requests (default: 0.4)")
    parser.add_argument("--out", type=Path, default=Path("output"))
    parser.add_argument("--state", type=Path, default=Path("state/seen.json"))
    parser.add_argument("--formats", default="csv,json,xlsx")
    parser.add_argument("--fresh", action="store_true",
                        help="ignore the checkpoint and start over")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )

    if args.fresh and args.state.exists():
        args.state.unlink()

    state = Checkpoint(args.state)
    books = crawl(args.pages, args.delay, state)
    formats = {f.strip().lower() for f in args.formats.split(",") if f.strip()}
    export(books, args.out, formats)
    return 0


if __name__ == "__main__":
    sys.exit(main())
