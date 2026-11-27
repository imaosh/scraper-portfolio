#!/usr/bin/env python3
"""
Hybrid Scraper — quotes.toscrape.com
=====================================

Most "JS-rendered" sites are not really unreachable: they call a JSON endpoint
that a normal HTTP client can hit directly. Booting a headless Chrome for that
is 50x slower and 200x heavier.

This script demonstrates the professional order of attack:

    1. Look for an XHR/JSON endpoint and call it with plain requests.
    2. Only if the markup is genuinely produced client-side, drive a real
       browser with Playwright.

Both paths return the same records, so the difference in wall-clock time is a
clean, honest benchmark you can show a client.

Usage
-----
    python3 scraper.py --mode auto      # try API, fall back to browser
    python3 scraper.py --mode api
    python3 scraper.py --mode browser
    python3 scraper.py --mode bench     # run both, print the comparison

Author: imaosh
License: MIT
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests

log = logging.getLogger("hybrid")

API_URL = "https://quotes.toscrape.com/api/quotes"
BROWSER_ENTRY = "https://quotes.toscrape.com/js/"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


@dataclass
class Quote:
    text: str
    author: str
    tags: str
    page: int
    source: str
    scraped_at: str


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# --------------------------------------------------------------------------- #
# Path 1 — the JSON endpoint (fast path)
# --------------------------------------------------------------------------- #
def fetch_via_api(pages: int, timeout: float = 20.0) -> list[Quote]:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})

    out: list[Quote] = []
    page = 1
    while page <= pages:
        t0 = time.perf_counter()
        resp = session.get(API_URL, params={"page": page}, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()
        elapsed = (time.perf_counter() - t0) * 1000

        quotes = payload.get("quotes", [])
        log.info("api page %d: %d quotes in %.0f ms", page, len(quotes), elapsed)

        for item in quotes:
            author = item.get("author") or {}
            out.append(
                Quote(
                    text=(item.get("text") or "").strip(),
                    author=author.get("name", "") if isinstance(author, dict) else str(author),
                    tags=";".join(item.get("tags") or []),
                    page=page,
                    source="api",
                    scraped_at=_now(),
                )
            )

        if not payload.get("has_next"):
            break
        page += 1

    return out


# --------------------------------------------------------------------------- #
# Path 2 — a real browser (slow path, but future-proof against DOM-only sites)
# --------------------------------------------------------------------------- #
def fetch_via_browser(pages: int, headless: bool = True) -> list[Quote]:
    from playwright.sync_api import sync_playwright

    out: list[Quote] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=headless,
            # --no-sandbox is required inside unprivileged containers (proot,
            # plain Docker without --cap-add=SYS_ADMIN); --disable-dev-shm-usage
            # avoids crashes when /dev/shm is small, which is common in CI.
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(user_agent=USER_AGENT, locale="en-US")
        page = context.new_page()

        url = BROWSER_ENTRY
        page_no = 0
        while url and page_no < pages:
            page_no += 1
            t0 = time.perf_counter()
            page.goto(url, wait_until="networkidle", timeout=45_000)
            # The markup only exists after the JS bundle has run, so wait for a
            # concrete element instead of sleeping a fixed number of seconds.
            page.wait_for_selector("div.quote", timeout=20_000)
            elapsed = (time.perf_counter() - t0) * 1000

            cards = page.query_selector_all("div.quote")
            log.info("browser page %d: %d quotes in %.0f ms", page_no, len(cards), elapsed)

            for card in cards:
                text = (card.query_selector("span.text").inner_text() or "").strip()
                author = (card.query_selector("small.author").inner_text() or "").strip()
                tags = [
                    (t.inner_text() or "").strip()
                    for t in card.query_selector_all("a.tag")
                ]
                out.append(
                    Quote(
                        text=text,
                        author=author,
                        tags=";".join(tags),
                        page=page_no,
                        source="browser",
                        scraped_at=_now(),
                    )
                )

            nxt = page.query_selector("li.next a")
            url = nxt.get_attribute("href") if nxt else None
            if url and not url.startswith("http"):
                url = "https://quotes.toscrape.com" + (
                    url if url.startswith("/") else "/js/" + url.lstrip("./")
                )

        context.close()
        browser.close()

    return out


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #
def export(quotes: list[Quote], out_dir: Path, name: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.csv"
    import csv

    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(asdict(quotes[0]).keys()))
        writer.writeheader()
        writer.writerows(asdict(q) for q in quotes)
    log.info("wrote %s (%d rows)", path, len(quotes))
    return path


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hybrid scraper demo")
    parser.add_argument("--mode", choices=("auto", "api", "browser", "bench"),
                        default="auto")
    parser.add_argument("--pages", type=int, default=3)
    parser.add_argument("--out", type=Path, default=Path("output"))
    parser.add_argument("--headed", action="store_true",
                        help="show the browser window")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)-7s %(message)s",
                        datefmt="%H:%M:%S")

    if args.mode == "bench":
        t0 = time.perf_counter()
        api_quotes = fetch_via_api(args.pages)
        api_s = time.perf_counter() - t0

        t0 = time.perf_counter()
        browser_quotes = fetch_via_browser(args.pages, headless=not args.headed)
        browser_s = time.perf_counter() - t0

        print("\n" + "=" * 52)
        print(f"{'method':10} {'rows':>6} {'seconds':>10} {'rows/s':>10}")
        print("-" * 52)
        print(f"{'json api':10} {len(api_quotes):>6} {api_s:>10.2f} {len(api_quotes)/api_s:>10.1f}")
        print(f"{'browser':10} {len(browser_quotes):>6} {browser_s:>10.2f} {len(browser_quotes)/browser_s:>10.1f}")
        print("-" * 52)
        print(f"browser is {browser_s / api_s:.1f}x slower for the same data")
        print("=" * 52 + "\n")

        export(api_quotes, args.out, "bench_api")
        export(browser_quotes, args.out, "bench_browser")
        return 0

    if args.mode == "api":
        quotes = fetch_via_api(args.pages)
        export(quotes, args.out, "quotes_api")
        return 0

    if args.mode == "browser":
        quotes = fetch_via_browser(args.pages, headless=not args.headed)
        export(quotes, args.out, "quotes_browser")
        return 0

    # auto
    try:
        quotes = fetch_via_api(args.pages)
        if quotes:
            export(quotes, args.out, "quotes_auto")
            return 0
        log.warning("api returned nothing, falling back to the browser")
    except (requests.RequestException, ValueError) as exc:
        log.warning("api path failed (%s), falling back to the browser", exc)

    quotes = fetch_via_browser(args.pages, headless=not args.headed)
    export(quotes, args.out, "quotes_auto")
    return 0


if __name__ == "__main__":
    sys.exit(main())
