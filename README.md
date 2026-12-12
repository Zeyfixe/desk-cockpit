# Desk Cockpit

Minimalist Swiss desk dashboard for an iPhone 5 (320x568) on iOS 10 Safari. Static site, no build step.

Four views behind a bottom tab bar (DESK, GLAND, ENEBA, MAC) plus a REFRESH button; each view fits 320x568 without scrolling. In landscape (568x320) a CSS media query stretches the layout to the full width: clock beside the four tiles, both train directions side by side with the weather strip below, calculator inputs beside the result, the three Mac gauges in one row.

- **DESK**: SBB/CFF station clock in SVG (red lollipop second hand sweeps in 58.5 s, pauses at 12, minute hand jumps), USD/CHF, EUR/CHF, CHF/TRY, S&P 500.
- **GLAND**: next three trains towards Geneva and towards Lausanne from Gland station (time, line, delay, quai, minutes left), weather for Gland (temperature, high/low, rain probability over the next 3 hours). `LATER` beside the status line pages through the following trains, three per direction, loading further timetable pages on demand up to 24 h ahead; `EARLIER` and `NOW` appear only while browsing, the header then reads `TRAINS 4–6`, and the board returns to the live view after 45 s without a tap.
- **ENEBA**: TRY to CHF arbitrage calculator with one-tap 250 / 500 / 1000 TRY presets. `cost = TRY amount x (1 - Eneba discount %) / (CHF/TRY rate) x 1.05` (the 5% fee is fixed), `net saved = Swiss Apple Store price - cost`, `net discount = net saved / Swiss Apple Store price`, rounded to 0.1%. Badge: green PROFITABLE above 10%, red BELOW 10% under it, outlined AT 10% LIMIT at exactly 10.0%. The Swiss Apple Store price is typed in by the user; the app does not look it up and ships no default. The rate row shows source, age and date of the rate, and refreshes on tap (the primary source publishes ECB reference rates once per working day). Inputs are kept on the device.
- **MAC**: CPU load, RAM used, battery and power source of the Mac, read every 2.5 s from `http://192.168.1.186:8080/` (`{"cpu":12.5,"ram":45.2,"battery":90,"plugged":true}`; `battery` and `plugged` are optional). Polls only while the view is on screen. One missed reply keeps the last values, two show `--` and OFFLINE. It is not part of the source count in the status line, so a sleeping Mac does not flag the dashboard. The Mac server must send `Access-Control-Allow-Origin: *`, and the dashboard must be opened over `http://`: Safari does not let an `https://` page read an `http://` address, and the view then says so.
- Strict ES5 (`var`, `XMLHttpRequest`), no grid / custom properties / service worker. No streak or sobriety counters.

## Theme

Monochrome monospace: black `#000000`, bone white `#E8E4D8`, greys; 1px solid rules; 3px bone-white accent bars on tiles and section headers; no blur, gradients, shadows or translucent layers. Font stack `"JetBrains Mono", "Courier New", monospace` everywhere, inputs included. JetBrains Mono 400 and 700 (latin subset, WOFF2 with WOFF fallback, SIL OFL 1.1, see `fonts/OFL.txt`) are bundled in `fonts/` because iOS does not ship it; glyphs outside the subset are avoided. Red and green are used only as signals: the clock's second hand, delays, failures and the Eneba badge.

## Modules

One file per module in `js/`, each registering `{ key, every, staleMs, pull(), render() }` with `js/core.js`, which handles requests, caching (localStorage) and the status line.

| File | Source | Refresh |
| --- | --- | --- |
| `markets.js` FX | 1. `api.frankfurter.dev` (ECB reference rates) 2. `open.er-api.com` 3. `currency-api` on jsDelivr, tried in order | 15 min |
| `markets.js` S&P 500 | `data/spx.json`, written by `scripts/update_spx.py` out of the Yahoo Finance chart API. Yahoo sends no CORS headers, so `.github/workflows/spx.yml` refreshes the file every 15 min during US market hours | 5 min |
| `rail.js` | `transport.opendata.ch/v1/stationboard`, station 8501031 (Gland); direction is decided by whether the train calls at Geneve (8501008) or Lausanne (8501120) | 1 min |
| `weather.js` | `api.open-meteo.com`, coordinates of Gland | 15 min |
| `eneba.js` | Uses the CHF/TRY rate of `markets.js` | on input |
| `mac.js` | `http://192.168.1.186:8080/` on the local network; standalone, not registered with `core.js` | 2.5 s |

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
python3 tests/run.py               # Playwright WebKit at 320x568 and 568x320: live APIs, fallback, offline, no data, stale, calculator, Mac monitor (mocked endpoint)
```

The tests run in current WebKit, not the 2016 engine; ES5 compliance is enforced statically.
