# Catalogue scraper

Paginated crawl of `books.toscrape.com` with detail-page enrichment.

```bash
python3 scraper.py --pages 3 --delay 0.4
```

Outputs `output/catalog_<timestamp>.{csv,json,xlsx}`.

| flag | meaning |
|---|---|
| `--pages N` | pages to crawl, `0` = all 50 |
| `--delay S` | minimum seconds between requests |
| `--formats` | comma list: `csv,json,xlsx` |
| `--fresh` | ignore `state/seen.json` and start over |
| `-v` | debug logging |
