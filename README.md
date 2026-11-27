# Python Web Scraping — Working Samples

**中文说明 → [README.zh-CN.md](README.zh-CN.md)**

Two production-shaped scrapers you can clone and run in two minutes.
They are not notebook demos: both handle retries, rate limiting, encoding, and
resumable runs, and both write clean data files a client can open immediately.

**What this repository proves**

| Capability | Where |
|---|---|
| Paginated crawl that follows the real "next" link | `project_a_catalog_scraper/` |
| Detail-page enrichment (fields only on the product page) | `project_a_catalog_scraper/` |
| Retry with exponential backoff + User-Agent rotation | both projects |
| Resumable crawl via JSON checkpoint | `project_a_catalog_scraper/` |
| Correct handling of mis-declared page encoding | `project_a_catalog_scraper/` |
| Clean export to CSV / JSON / formatted Excel | both projects |
| Headless-browser scraping of client-rendered pages | `project_b_js_render/` |
| Cost decision: probe the JSON API before booting a browser | `project_b_js_render/` |

---

## Project A — Catalogue scraper

**Target:** `books.toscrape.com` (a public sandbox site built for scraping practice)

Crawls the catalogue page by page, opens every product page, and merges the
listing data with detail-only fields into a single flat table.

**11 fields per record**

`title`, `price_gbp`, `availability`, `rating`, `category`, `upc`, `reviews`,
`description`, `product_url`, `image_url`, `scraped_at`

**Run it**

```bash
cd project_a_catalog_scraper
python3 scraper.py --pages 3            # 60 products, csv + json + xlsx
python3 scraper.py --pages 0 --delay 0.3   # whole site, 1000 products
python3 scraper.py --formats csv --fresh   # start over, csv only
```

**Sample output**

```
title            A Light in the Attic
price_gbp        51.77
availability     In stock
rating           3
category         Poetry
upc              a897fe39b1053632
reviews          0
description      It's hard to imagine a world without A Light in the Attic...
scraped_at       2026-11-27T14:49:16+00:00
```

**Engineering notes**

- **Pagination** — reads `li.next a` each round instead of assuming
  `page-{n}.html`. Survives a site that changes its URL scheme.
- **Rate limiting** — `--delay` enforces a minimum gap between requests; the
  default 0.4 s keeps a single worker under one request per second.
- **Retries** — `urllib3.Retry` on connect/read plus backoff on 429 / 5xx.
  A dropped connection mid-run is logged and recovered, not fatal.
- **Encoding** — the target omits `charset` from its headers, so `requests`
  falls back to ISO-8859-1 and turns `£` into `Â£`. The client pins UTF-8.
- **Resumability** — every finished product URL is written to
  `state/seen.json`; rerunning skips them, so a crash at product 800 of 1000
  costs one page, not the whole job.
- **Excel output** — column widths set, header row frozen; the file is
  readable without the client touching a single cell.

---

## Project B — Hybrid scraper (API first, browser second)

**Target:** `quotes.toscrape.com`

The instinct when a page looks JavaScript-rendered is to reach for Selenium.
Usually the page is just calling a JSON endpoint that a plain HTTP client can
hit directly — far cheaper, far faster. This project measures the difference
instead of guessing it.

```bash
cd project_b_js_render
python3 scraper.py --mode bench      # run both paths, compare
python3 scraper.py --mode api
python3 scraper.py --mode browser
python3 scraper.py --mode auto       # try API, fall back to browser
```

**Measured result** (3 pages, 30 records, single-threaded, on a modest machine)

| method | rows | seconds | rows/s |
|---|---|---|---|
| JSON API | 30 | 2.71 | 11.1 |
| Headless browser | 30 | 11.02 | 2.7 |

The browser path is **4.1× slower** for identical data, and that gap widens
with volume because each page pays navigation + JS execution + render cost.
On a 10,000-record job that is the difference between one hour and four.

The browser path is still implemented properly — it waits for `div.quote`
rather than sleeping a fixed number of seconds, so it does not flake on slow
networks. It exists for the sites that genuinely need it.

---

## Quick start

```bash
git clone <this repo>
cd scraper-portfolio
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium        # only needed for project B browser mode
```

Python 3.10+. Tested on 3.12.

---

## Scope of work

I take on:

- One-off extraction — a site, a list of fields, delivered as Excel or CSV
- Scheduled monitoring — daily price / stock / listing tracking with alerting
- API and request-signature reverse engineering when there is no clean endpoint
- Data cleaning and deduplication — the part clients actually pay for
- Reusable pipelines — code you can run yourself after handover

**Contact:** [open an issue](../../issues/new/choose) with the target URL and the
fields you need — I reply with feasibility, timeline and a quote.

---

## Notes

Both targets are public sites published specifically for scraping practice.
The crawlers default to a polite request rate and should be pointed at any
other site only with that site's permission and within its terms.

MIT licensed.
