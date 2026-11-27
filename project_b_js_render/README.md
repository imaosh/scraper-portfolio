# Hybrid scraper: JSON API first, headless browser second

```bash
python3 scraper.py --mode bench
```

| method | rows | seconds | rows/s |
|---|---|---|---|
| JSON API | 30 | 2.71 | 11.1 |
| Headless browser | 30 | 11.02 | 2.7 |

The browser path is 4.1x slower for identical data. Probe for an endpoint
before paying for a browser.

Modes: `api`, `browser`, `auto` (API with browser fallback), `bench`.
