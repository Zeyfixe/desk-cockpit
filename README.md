# Desk Cockpit

Minimalist Swiss desk dashboard for an iPhone 5 (320x568) on iOS 10 Safari. Static site, no build step.

Three views behind a bottom tab bar (DESK, GLAND, ENEBA) plus a REFRESH button; each view fits 320x568 without scrolling.

- **DESK**: SBB/CFF station clock in SVG (red lollipop second hand sweeps in 58.5 s, pauses at 12, minute hand jumps), USD/CHF, EUR/CHF, CHF/TRY, S&P 500.
- **GLAND**: next two trains towards Geneva and towards Lausanne from Gland station (time, line, delay, quai, minutes left), weather for Gland (temperature, high/low, rain probability over the next 3 hours), next three appointments.
- **ENEBA**: TRY to CHF margin calculator. `cost = TRY price x (1 - discount %) / (CHF/TRY rate) x 1.05`, `margin = CHF reference price - cost`. The 5% fee is fixed; inputs are kept on the device.
- Strict ES5 (`var`, `XMLHttpRequest`), no grid / custom properties / service worker. No streak or sobriety counters.

## Modules

One file per module in `js/`, each registering `{ key, every, staleMs, pull(), render() }` with `js/core.js`, which handles requests, caching (localStorage) and the status line.

| File | Source | Refresh |
| --- | --- | --- |
| `markets.js` FX | 1. `api.frankfurter.dev` (ECB reference rates) 2. `open.er-api.com` 3. `currency-api` on jsDelivr, tried in order | 15 min |
| `markets.js` S&P 500 | `data/spx.json`, written by `scripts/update_spx.py` out of the Yahoo Finance chart API. Yahoo sends no CORS headers, so `.github/workflows/spx.yml` refreshes the file every 15 min during US market hours | 5 min |
| `rail.js` | `transport.opendata.ch/v1/stationboard`, station 8501031 (Gland); direction is decided by whether the train calls at Geneve (8501008) or Lausanne (8501120) | 1 min |
| `weather.js` | `api.open-meteo.com`, coordinates of Gland | 15 min |
| `schedule.js` | `data/schedule.json` in this repo | 10 min |
| `eneba.js` | Uses the CHF/TRY rate of `markets.js` | on input |

## Appointments

No calendar account is connected. Edit `data/schedule.json` (times are local device time; `end` and `location` are optional; a date without time is an all-day item):

```json
{
  "items": [
    { "title": "Kine", "start": "2026-12-14T09:30", "location": "Gland" },
    { "title": "Day off", "start": "2026-12-19" }
  ]
}
```

The file is public if the repository is public, so keep titles free of private details.

## Status line

| Marker | Meaning |
| --- | --- |
| Filled white square, `SOURCE · age` | Last request succeeded; age is the age of the quote |
| Hollow square, `STALE age · SOURCE` | Request succeeded but the data is older than the module limit (4 days for markets, 5 min for trains, 2 h for weather) |
| Red square, `OFFLINE · CACHED age` | Request failed; last saved value (localStorage) is shown |
| Red square, `NO DATA · SOURCE DOWN` | Request failed and nothing is cached |

The line above the tab bar sums up all sources. REFRESH reloads every module.

## Install on the iPhone

Open the site in Safari, Share, Add to Home Screen. It launches full screen (`apple-mobile-web-app-capable`).

## Run and test

```sh
python3 -m http.server 8000        # then open http://localhost:8000
sh tests/check_es5.sh              # parses js/*.js as ES5, greps for ES6+ APIs and unsupported CSS
python3 tests/run.py               # Playwright WebKit at 320x568: live APIs, fallback, offline, no data, stale, calculator
```

The tests run in current WebKit, not the 2016 engine; ES5 compliance is enforced statically.
