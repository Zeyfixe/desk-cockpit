# Desk Cockpit

Minimalist Swiss desk dashboard for an iPhone 5 (320x568) on iOS 10 Safari. Static site, no build step.

- SBB/CFF station clock in SVG: red lollipop second hand sweeps in 58.5 s, pauses at 12, minute hand jumps.
- USD/CHF, EUR/CHF, CHF/TRY (with `100 TRY = x CHF` for Eneba arbitrage), S&P 500.
- Strict ES5 (`var`, `XMLHttpRequest`), no grid / custom properties / service worker.

## Data sources

| Tile | Source | Notes |
| --- | --- | --- |
| FX | 1. `api.frankfurter.dev` (ECB reference rates) 2. `open.er-api.com` 3. `currency-api` on jsDelivr | Tried in order; daily rates |
| S&P 500 | `data/spx.json`, written by `scripts/update_spx.py` from the Yahoo Finance chart API | Yahoo sends no CORS headers, so `.github/workflows/spx.yml` refreshes the file every 15 min during US market hours |

## Tile states

| Marker | Meaning |
| --- | --- |
| Filled white square, `SOURCE · age` | Last request succeeded; age is the age of the quote |
| Hollow square, `STALE age · SOURCE` | Request succeeded but the quote is older than 4 days |
| Red square, `OFFLINE · CACHED age` | All sources failed; last saved value (localStorage) shown dimmed |
| Red square, `NO DATA · SOURCES DOWN` | All sources failed and nothing is cached |

Tap any tile or the footer to refresh. FX refreshes every 15 min, S&P every 5 min.

## Install on the iPhone

Open the site in Safari, Share, Add to Home Screen. It launches full screen (`apple-mobile-web-app-capable`).

## Run and test

```sh
python3 -m http.server 8000        # then open http://localhost:8000
sh tests/check_es5.sh              # parses js/app.js as ES5, greps for ES6+ APIs and unsupported CSS
python3 tests/run.py               # Playwright WebKit at 320x568: live, fallback, offline, no data, stale
```

The tests run in current WebKit, not the 2016 engine; ES5 compliance is enforced statically.
