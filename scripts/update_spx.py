#!/usr/bin/env python3
"""Fetch the S&P 500 from Yahoo Finance (no CORS, so not callable from the page) into data/spx.json."""
import json
import os
import sys
import time
import urllib.request

URL = "https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?interval=1d&range=5d"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "spx.json")


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        res = json.load(r)["chart"]["result"][0]
    meta = res["meta"]
    price = float(meta["regularMarketPrice"])
    closes = [c for c in res["indicators"]["quote"][0]["close"] if c is not None]
    prev = closes[-2] if len(closes) > 1 else meta.get("chartPreviousClose")
    if price <= 0:
        raise ValueError("bad price")
    out = {
        "symbol": "^GSPC",
        "price": round(price, 2),
        "previousClose": round(float(prev), 2) if prev else None,
        "marketTime": int(meta["regularMarketTime"]),
        "fetchedAt": int(time.time()),
        "source": "Yahoo Finance chart API",
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(out)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # keep the last good file on failure
        print("update failed:", e, file=sys.stderr)
        sys.exit(1)
