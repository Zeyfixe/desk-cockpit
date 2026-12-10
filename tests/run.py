#!/usr/bin/env python3
"""Layout, live-API and failure-state tests in Playwright WebKit at 320x568.
ES5 syntax and API use are checked statically by tests/check_es5.sh.
The live checks call the real endpoints, so they need network access."""
import functools, http.server, json, os, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "tests", "out")
os.makedirs(OUT, exist_ok=True)
fails = []

def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (" | " + str(detail) if detail != "" else ""))
    if not cond:
        fails.append(name)

SNAP = """() => {
  function t(id) { return document.getElementById(id).textContent; }
  function rows(id, sel) { var o = [], n = document.getElementById(id).querySelectorAll(sel), i; for (i = 0; i < n.length; i++) { o.push(n[i].textContent); } return o; }
  var over = [], all = document.querySelectorAll('.val,.sub,.st,.dep,.at,.ap1,.mh,.fix,.big,.note,#sync,#wx-side div,#wx-temp'), i, e;
  for (i = 0; i < all.length; i++) { e = all[i]; if (e.offsetParent && e.scrollWidth > e.clientWidth + 1 && e.className !== 'at') { over.push(e.id || e.className); } }
  var small = [], tg = document.querySelectorAll('.tab,.row input'), r;
  for (i = 0; i < tg.length; i++) { r = tg[i].getBoundingClientRect(); if (tg[i].offsetParent && (r.width < 44 || r.height < 43)) { small.push(tg[i].id); } }
  var views = ['desk', 'gland', 'eneba'], clip = [];
  for (i = 0; i < views.length; i++) { e = document.getElementById('v-' + views[i]); if (e.scrollHeight > e.clientHeight) { clip.push(views[i]); } }
  return { usd: t('t-usd'), tryv: document.getElementById('t-try').children[1].textContent, spx: t('t-spx'),
    rail: t('rail-st'), ge: rows('rail-ge', '.dep'), ls: rows('rail-ls', '.dep'),
    wx: t('wx-st'), temp: t('wx-temp'), hilo: t('wx-hilo'), rain: t('wx-rain'), label: t('wx-label'),
    sched: t('sched-st'), ap: rows('sched-list', '.ap'),
    cost: t('en-cost'), margin: t('en-margin'), pct: t('en-pct'), enst: t('en-st'),
    sync: t('sync'), over: over, small: small, clip: clip,
    docW: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight,
    ticks: document.getElementById('ticks').childNodes.length, sh: document.getElementById('sh').getAttribute('transform') };
}"""

Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
Handler.log_message = lambda *a: None
srv = socketserver.TCPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:%d/" % srv.server_address[1]
EXTERNAL = lambda u: not u.startswith(URL) or "/data/" in u

def local(fmt, offset):
    return time.strftime(fmt, time.localtime(time.time() + offset))

ITEMS = {"items": [
    {"title": "Past item", "start": local("%Y-%m-%dT%H:%M", -3 * 86400)},
    {"title": "Dentist", "start": local("%Y-%m-%dT09:30", 3 * 86400)},
    {"title": "Kiné", "start": local("%Y-%m-%dT%H:%M", 5 * 3600), "location": "Gland"},
]}

def settle(page, cond, timeout=45000):
    page.wait_for_function("document.getElementById('sync').textContent.indexOf('SYNCING') < 0 && (" + cond + ")", timeout=timeout)

def views(page, prefix):
    for v in ("desk", "gland", "eneba"):
        page.tap("#tab-" + v)
        page.wait_for_timeout(150)
        s = page.evaluate(SNAP)
        check(prefix + ": " + v + " view fits, no overflow", s["over"] == [] and s["clip"] == [] and s["small"] == [] and s["docW"] <= 320 and s["docH"] <= 568,
              (s["over"], s["clip"], s["small"], s["docW"], s["docH"]))
        page.screenshot(path=os.path.join(OUT, prefix + "-" + v + ".png"))
    return s

with sync_playwright() as p:
    b = p.webkit.launch()
    ctx = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))

    # 1. live, real endpoints, real (empty) schedule file
    page.goto(URL)
    settle(page, "document.getElementById('sync').textContent.indexOf('SYNC \u2013') < 0")
    s = page.evaluate(SNAP); print(json.dumps(s, ensure_ascii=False))
    check("live: all sources ok", s["sync"].startswith("ALL SOURCES OK"), s["sync"])
    check("live: FX plausible with source", "FRANKFURTER" in s["usd"] and 5 < float(s["tryv"]) < 500, s["usd"])
    check("live: S&P with source", "YAHOO/REPO" in s["spx"], s["spx"])
    check("live: departures both directions with quai and minutes", "OPENDATA.CH" in s["rail"] and all("QUAI" in r and ("MIN" in r or "NOW" in r or "H" in r) for r in s["ge"] + s["ls"]) and len(s["ge"]) == 2 and len(s["ls"]) == 2, (s["ge"], s["ls"]))
    check("live: weather temp, high/low, rain 3h", "OPEN-METEO" in s["wx"] and "\u00b0" in s["temp"] and "HIGH" in s["hilo"] and "%" in s["rain"] and s["label"].strip() != "", (s["temp"], s["hilo"], s["rain"], s["label"]))
    check("live: empty schedule file says so", "NO UPCOMING ITEMS" in s["ap"][0] and "REPO FILE" in s["sched"], s["ap"])
    check("clock: 60 ticks", s["ticks"] == 60)
    page.wait_for_timeout(1200)
    check("clock: second hand moves", page.evaluate(SNAP)["sh"] != s["sh"])
    views(page, "1-live")

    # 2. schedule items + Eneba maths
    page.route("**/data/schedule.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(ITEMS)))
    page.tap("#tab-refresh")
    settle(page, "document.getElementById('sched-list').textContent.indexOf('KIN') > -1")
    s = page.evaluate(SNAP)
    check("schedule: sorted, past dropped", "KIN\u00c9 \u00b7 GLAND" in s["ap"][0] and ("IN 4 H" in s["ap"][0] or "IN 5 H" in s["ap"][0]) and "DENTIST" in s["ap"][1] and "PAST" not in "".join(s["ap"]), s["ap"])
    page.tap("#tab-eneba")
    page.fill("#en-try", "1500"); page.fill("#en-disc", "12"); page.fill("#en-ref", "29.90")
    s = page.evaluate(SNAP)
    cost = 1500 * 0.88 / float(s["tryv"]) * 1.05
    check("eneba: cost and margin", abs(float(s["cost"]) - cost) < 0.006 and abs(float(s["margin"].replace("+", "").replace("\u2212", "-")) - (29.90 - cost)) < 0.011, (s["cost"], s["margin"], s["pct"]))
    page.fill("#en-ref", "5")
    s = page.evaluate(SNAP)
    check("eneba: negative margin flagged", s["margin"].startswith("\u2212") and "dn" in page.get_attribute("#en-margin", "class"), s["margin"])
    page.fill("#en-ref", "29.90")
    views(page, "2-items")

    # 3. primary FX down -> next source
    page.route("**/api.frankfurter.dev/**", lambda r: r.abort())
    page.tap("#tab-refresh")
    settle(page, "document.getElementById('t-usd').textContent.indexOf('OPEN.ER-API') > -1")
    check("fallback: second FX source used", True)

    # 4. everything down, cache present
    page.unroute("**/data/schedule.json*")
    page.route("**/*", lambda r: r.abort() if EXTERNAL(r.request.url) else r.continue_())
    page.reload()
    settle(page, "document.getElementById('sync').textContent.indexOf('OFFLINE') === 0", 90000)
    s = page.evaluate(SNAP); print(json.dumps(s, ensure_ascii=False))
    check("offline: every module shows cached data", all("OFFLINE \u00b7 CACHED" in s[k] for k in ("usd", "spx", "rail", "wx", "sched", "enst")), s["sync"])
    check("offline: departures and weather kept", "QUAI" in s["ge"][0] and "\u00b0" in s["temp"] and "KIN" in s["ap"][0])
    check("offline: eneba inputs kept, rate flagged", "RATE NOT LIVE" in s["pct"] and s["cost"] != "\u2013", s["pct"])
    views(page, "4-offline")

    # 5. garbage payloads, nothing cached
    page.evaluate("() => { localStorage.clear(); }")
    page.unroute("**/*")
    page.route("**/*", lambda r: r.fulfill(status=200, body="<html>oops") if EXTERNAL(r.request.url) else r.continue_())
    page.reload()
    settle(page, "document.getElementById('sync').textContent.indexOf('OFFLINE') === 0", 90000)
    s = page.evaluate(SNAP); print(json.dumps(s, ensure_ascii=False))
    check("no data: every module says so", all("NO DATA" in s[k] for k in ("usd", "spx", "rail", "wx", "sched", "enst")))
    check("no data: placeholders, calculator disabled", s["temp"] == "\u2013" and "NO RATE" in s["pct"] and "UNAVAILABLE" in s["ap"][0], (s["temp"], s["pct"], s["ap"][0]))
    views(page, "5-nodata")

    # 6. valid but odd payloads: no trains listed, stale quote
    page.unroute("**/*")
    page.route("**/transport.opendata.ch/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"stationboard":[]}'))
    page.route("**/data/spx.json*", lambda r: r.fulfill(status=200, content_type="application/json", body='{"price":7000.1,"previousClose":6900,"marketTime":%d}' % (time.time() - 40 * 86400)))
    page.reload()
    settle(page, "document.getElementById('t-spx').textContent.indexOf('STALE') > -1 && document.getElementById('rail-st').textContent.indexOf('OPENDATA') > -1")
    s = page.evaluate(SNAP)
    check("stale S&P flagged", "STALE 40D" in s["spx"], s["spx"])
    check("empty board handled", "NO DEPARTURE LISTED" in s["ge"][0], s["ge"])
    views(page, "6-odd")

    check("no JS errors", errs == [], errs)
    b.close()

srv.shutdown()
print("FAILED: %s" % fails if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
