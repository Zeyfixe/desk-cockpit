#!/usr/bin/env python3
"""Layout, live-API and failure-state tests in Playwright WebKit at 320x568 and 568x320 (landscape).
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
  var over = [], all = document.querySelectorAll('.val,.sub,.st,.dep,.mh,.fix,.big,.note,.badge,.pre,#sync,#wx-side div,#wx-temp'), i, e;
  for (i = 0; i < all.length; i++) { e = all[i]; if (e.offsetParent && e.scrollWidth > e.clientWidth + 1) { over.push(e.id || e.className); } }
  var small = [], tg = document.querySelectorAll('.tab,.row input,.pre,#en-raterow'), r;
  for (i = 0; i < tg.length; i++) { r = tg[i].getBoundingClientRect(); if (tg[i].offsetParent && (r.width < 44 || r.height < 43)) { small.push(tg[i].id); } }
  var views = ['desk', 'gland', 'eneba'], clip = [];
  for (i = 0; i < views.length; i++) { e = document.getElementById('v-' + views[i]); if (e.scrollHeight > e.clientHeight) { clip.push(views[i]); } }
  return { usd: t('t-usd'), tryv: document.getElementById('t-try').children[1].textContent, spx: t('t-spx'),
    rail: t('rail-st'), ge: rows('rail-ge', '.dep'), ls: rows('rail-ls', '.dep'),
    wx: t('wx-st'), temp: t('wx-temp'), hilo: t('wx-hilo'), rain: t('wx-rain'), label: t('wx-label'),
    badge: t('en-badge'), bcls: document.getElementById('en-badge').className, rate: t('en-rate'), cost: t('en-cost'), margin: t('en-margin'), pct: t('en-pct'), enst: t('en-st'),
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

    # 1. live, real endpoints, real endpoints
    page.goto(URL)
    settle(page, "document.getElementById('sync').textContent.indexOf('SYNC \u2013') < 0")
    s = page.evaluate(SNAP); print(json.dumps(s, ensure_ascii=False))
    check("live: all sources ok", s["sync"].startswith("ALL SOURCES OK"), s["sync"])
    check("live: FX plausible with source", "FRANKFURTER" in s["usd"] and 5 < float(s["tryv"]) < 500, s["usd"])
    check("live: S&P with source", "YAHOO/REPO" in s["spx"], s["spx"])
    check("live: departures both directions with quai and minutes", "OPENDATA.CH" in s["rail"] and all("QUAI" in r and ("MIN" in r or "NOW" in r or "H" in r) for r in s["ge"] + s["ls"]) and len(s["ge"]) == 3 and len(s["ls"]) == 3, (s["ge"], s["ls"]))
    check("live: weather temp, high/low, rain 3h", "OPEN-METEO" in s["wx"] and "\u00b0" in s["temp"] and "HIGH" in s["hilo"] and "%" in s["rain"] and s["label"].strip() != "", (s["temp"], s["hilo"], s["rain"], s["label"]))
    FONT = "'12px JetBrains Mono'"
    fonts = page.evaluate("() => [document.fonts.check(" + FONT + "), document.fonts.check(" + FONT.replace("12px", "bold 12px") + "), getComputedStyle(document.body).fontFamily, getComputedStyle(document.getElementById('en-try')).fontFamily]")
    check("theme: JetBrains Mono loaded, monospace stack on body and inputs", fonts[0] and fonts[1] and all("JetBrains Mono" in f and "Courier New" in f and f.endswith("monospace") for f in fonts[2:]), fonts)
    bg = page.evaluate("() => [getComputedStyle(document.body).backgroundColor, getComputedStyle(document.body).color]")
    check("theme: bone white on black", bg == ["rgb(0, 0, 0)", "rgb(232, 228, 216)"], bg)
    check("clock: 60 ticks", s["ticks"] == 60)
    page.wait_for_timeout(1200)
    check("clock: second hand moves", page.evaluate(SNAP)["sh"] != s["sh"])
    views(page, "1-live")

    # 2. Eneba calculator at the live rate, then at a fixed rate of 50 TRY per CHF
    page.tap("#tab-eneba")
    page.fill("#en-try", "1500"); page.fill("#en-disc", "12"); page.fill("#en-ref", "29.90")
    s = page.evaluate(SNAP)
    cost = 1500 * 0.88 / float(s["tryv"]) * 1.05
    check("eneba: cost and net saved at live rate", abs(float(s["cost"]) - cost) < 0.006 and abs(float(s["margin"].replace("+", "")) - (29.90 - cost)) < 0.011 and s["rate"] == s["tryv"], (s["cost"], s["margin"], s["pct"]))
    check("eneba: rate source and timestamp shown", "FRANKFURTER" in s["enst"] and "RATE " in s["enst"], s["enst"])

    page.route("**/api.frankfurter.dev/**", lambda r: r.fulfill(status=200, content_type="application/json",
               body=json.dumps({"base": "CHF", "date": time.strftime("%Y-%m-%d", time.gmtime()), "rates": {"USD": 1.16, "EUR": 1.07, "TRY": 50}})))
    page.tap("#en-raterow")
    page.wait_for_function("document.getElementById('en-rate').textContent === '50.00'")
    check("eneba: tapping the rate row refreshes the rate", True)
    page.fill("#en-disc", "0")
    for n, c in (("250", "5.25"), ("500", "10.50"), ("1000", "21.00")):
        page.tap("#en-p" + n)
        s = page.evaluate(SNAP)
        check("eneba: preset " + n, page.input_value("#en-try") == n and s["cost"] == c and "cur" in page.get_attribute("#en-p" + n, "class"), s["cost"])
    for ref, cls, txt, pct in (("23.40", "good", "PROFITABLE", "10.3%"), ("23.30", "bad", "BELOW 10%", "9.9%"),
                               ("23.3333", "edge", "AT 10% LIMIT", "10.0% \u00b7 NOT ABOVE"), ("30", "good", "PROFITABLE", "30.0%")):
        page.fill("#en-ref", ref)
        s = page.evaluate(SNAP)
        check("eneba: badge at Apple CH " + ref, cls in s["bcls"] and s["badge"] == txt and pct in s["pct"], (s["bcls"], s["badge"], s["pct"], s["margin"]))
        page.screenshot(path=os.path.join(OUT, "2-badge-" + cls + ".png"))
    check("eneba: net saved = Apple CH - cost", s["margin"] == "+9.00", s["margin"])
    page.fill("#en-disc", "20")
    s = page.evaluate(SNAP)
    check("eneba: discount applied before fee", s["cost"] == "16.80" and s["margin"] == "+13.20", (s["cost"], s["margin"]))
    page.fill("#en-ref", "5")
    s = page.evaluate(SNAP)
    check("eneba: loss shown red", s["margin"].startswith("\u2212") and "dn" in page.get_attribute("#en-margin", "class") and "bad" in s["bcls"], (s["margin"], s["badge"]))
    page.fill("#en-ref", "")
    s = page.evaluate(SNAP)
    check("eneba: no Apple price, no badge", s["badge"] == "\u2013" and "ENTER THE APPLE CH PRICE" in s["pct"], (s["badge"], s["pct"]))
    page.fill("#en-ref", "30"); page.fill("#en-disc", "0")
    page.unroute("**/api.frankfurter.dev/**")
    views(page, "2-eneba")

    # 3. primary FX down -> next source
    page.route("**/api.frankfurter.dev/**", lambda r: r.abort())
    page.tap("#tab-refresh")
    settle(page, "document.getElementById('t-usd').textContent.indexOf('OPEN.ER-API') > -1")
    check("fallback: second FX source used", True)

    # 4. everything down, cache present
    page.route("**/*", lambda r: r.abort() if EXTERNAL(r.request.url) else r.continue_())
    page.reload()
    settle(page, "document.getElementById('sync').textContent.indexOf('OFFLINE') === 0", 90000)
    s = page.evaluate(SNAP); print(json.dumps(s, ensure_ascii=False))
    check("offline: every module shows cached data", all("OFFLINE \u00b7 CACHED" in s[k] for k in ("usd", "spx", "rail", "wx", "enst")), s["sync"])
    check("offline: departures and weather kept", "QUAI" in s["ge"][0] and "\u00b0" in s["temp"])
    check("offline: eneba inputs kept, rate flagged", "RATE NOT LIVE" in s["pct"] and s["cost"] != "\u2013", s["pct"])
    views(page, "4-offline")

    # 5. garbage payloads, nothing cached
    page.evaluate("() => { localStorage.clear(); }")
    page.unroute("**/*")
    page.route("**/*", lambda r: r.fulfill(status=200, body="<html>oops") if EXTERNAL(r.request.url) else r.continue_())
    page.reload()
    settle(page, "document.getElementById('sync').textContent.indexOf('OFFLINE') === 0", 90000)
    s = page.evaluate(SNAP); print(json.dumps(s, ensure_ascii=False))
    check("no data: every module says so", all("NO DATA" in s[k] for k in ("usd", "spx", "rail", "wx", "enst")))
    check("no data: placeholders, calculator disabled", s["temp"] == "\u2013" and "NO RATE" in s["pct"], (s["temp"], s["pct"]))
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

    # 7. fonts. This machine has JetBrains Mono installed, so local() is stripped from the CSS
    #    to prove the bundled files load, then the files are blocked to check the fallback.
    css = open(os.path.join(ROOT, "css", "style.css")).read()
    css = css.replace('local("JetBrains Mono"), local("JetBrainsMono-Regular"), ', "").replace('local("JetBrains Mono Bold"), local("JetBrainsMono-Bold"), ', "")
    check("fonts: local() stripped for test", "local(" not in css)
    FACES = "() => { var o = []; document.fonts.forEach(function (f) { o.push(f.status); }); return o; }"
    for name, block in (("7-webfont", False), ("7-fallback-font", True)):
        pg = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, has_touch=True, is_mobile=True).new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        got = []
        pg.on("requestfinished", lambda r: got.append(r.url.split("/")[-1]) if "/fonts/" in r.url else None)
        pg.route("**/css/style.css", lambda r: r.fulfill(status=200, content_type="text/css", body=css))
        if block:
            pg.route("**/fonts/**", lambda r: r.abort())
        pg.goto(URL)
        settle(pg, "document.getElementById('sync').textContent.indexOf('ALL SOURCES OK') === 0")
        pg.wait_for_timeout(500)
        st = pg.evaluate(FACES)
        if block:
            check("fonts: bundled files blocked, fallback in use", st == ["error", "error"], st)
        else:
            check("fonts: bundled JetBrains Mono 400 and 700 load over HTTP", st == ["loaded", "loaded"] and sorted(got) == ["jetbrains-mono-latin-400-normal.woff2", "jetbrains-mono-latin-700-normal.woff2"], (st, got))
        views(pg, name)

    # 8. landscape 568x320: full width used, nothing clipped or overlapping
    LAND = """(v) => {
      function r(id) { var b = document.getElementById(id).getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; }
      return { app: r('app'), clock: r('clockwrap'), tiles: r('tiles'), spx: r('t-spx'), ge: r('rail-ge'), ls: r('rail-ls'), wx: r('m-wx'), wxst: r('wx-st'),
        tryrow: r('en-try'), ref: r('en-ref'), rate: r('en-raterow'), res: r('en-res'), note: document.querySelector('#m-eneba .note').getBoundingClientRect().bottom, refresh: r('tab-refresh'), view: r('v-' + v) };
    }"""
    pg = b.new_context(viewport={"width": 568, "height": 320}, device_scale_factor=2, has_touch=True, is_mobile=True).new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    settle(pg, "document.getElementById('sync').textContent.indexOf('ALL SOURCES OK') === 0")
    for v in ("desk", "gland", "eneba"):
        pg.tap("#tab-" + v)
        pg.wait_for_timeout(150)
        s = pg.evaluate(SNAP); g = pg.evaluate(LAND, v)
        check("landscape: " + v + " view fits 568x320, no overflow", s["over"] == [] and s["clip"] == [] and s["small"] == [] and s["docW"] <= 568 and s["docH"] <= 320,
              (s["over"], s["clip"], s["small"], s["docW"], s["docH"]))
        check("landscape: " + v + " spans the full width", g["app"][0] == 0 and g["app"][2] == 568 and g["refresh"][2] == 568 and g["refresh"][3] == 320, (g["app"], g["refresh"]))
        if v == "desk":
            check("landscape: clock left, tiles to the right edge", g["clock"][2] <= g["tiles"][0] and g["tiles"][2] == 568 and g["spx"][2] == 568 and g["spx"][3] <= g["view"][3], g)
        if v == "gland":
            check("landscape: directions side by side, weather below", g["ge"][1] == g["ls"][1] and g["ge"][2] + 12 <= g["ls"][0] and g["ls"][2] <= 568 and g["wx"][1] >= max(g["ge"][3], g["ls"][3]) and g["wx"][3] <= g["view"][3], g)
        if v == "eneba":
            check("landscape: inputs left, result right", g["tryrow"][2] <= g["rate"][0] and g["ref"][0] == g["tryrow"][0] and g["ref"][1] == g["tryrow"][1] + 98 and g["ref"][3] <= g["view"][3] and g["res"][2] <= 568 and g["note"] <= g["view"][3], g)
        pg.screenshot(path=os.path.join(OUT, "8-landscape-" + v + ".png"))

    check("no JS errors", errs == [], errs)
    b.close()

srv.shutdown()
print("FAILED: %s" % fails if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
