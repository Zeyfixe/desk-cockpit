#!/usr/bin/env python3
"""Layout, live-API and failure-state tests in Playwright WebKit at 320x568 and 568x320 (landscape).
ES5 syntax and API use are checked statically by tests/check_es5.sh.
The live checks call the real endpoints, so they need network access."""
import functools, http.server, json, os, socketserver, sys, threading, time
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "tests", "out")
os.makedirs(OUT, exist_ok=True)
fails = []

def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (" | " + str(detail) if detail != "" else ""))
    if not cond:
        fails.append(name)

CARD_STYLE = [["1px", "rgb(232, 228, 216)", "rgba(0, 0, 0, 0)"], ["small-caps", "rgb(232, 228, 216)", True], "rgb(232, 228, 216)", ["1px", "rgb(232, 228, 216)"]]
CARD = """() => {
  var card = document.getElementById('pp-card'), cs = getComputedStyle(card), nm = getComputedStyle(document.getElementById('pp-name')), rl = document.getElementById('pp-rule');
  var b = card.getBoundingClientRect(), m = document.getElementById('m-pp').getBoundingClientRect(), kids = card.children, bad = [], i, r, last = b.top + 1, e;
  if (b.left < m.left || b.right > m.right || b.top < m.top || b.bottom > m.bottom || card.scrollHeight > card.clientHeight || card.scrollWidth > card.clientWidth) { bad.push('card'); }
  for (i = 0; i < kids.length; i++) {
    e = kids[i]; r = e.getBoundingClientRect();
    if (r.top < last || r.bottom > b.bottom - 1 || r.left < b.left + 1 || r.right > b.right - 1 || e.scrollWidth > e.clientWidth || e.scrollHeight > e.clientHeight) { bad.push(e.id || e.className); }
    last = r.bottom;
  }
  r = document.getElementById('pp-st').getBoundingClientRect();
  if (r.left < kids[0].getBoundingClientRect().left + 128 || document.getElementById('pp-n').getBoundingClientRect().left < kids[5].getBoundingClientRect().left + 122) { bad.push('rows collide'); }
  return { style: [[cs.borderTopWidth, cs.borderTopColor, cs.backgroundColor], [nm.fontVariantCaps || nm.fontVariant, nm.color, /Georgia.*serif$/.test(nm.fontFamily)],
    getComputedStyle(card.querySelector('.dot')).backgroundColor, [rl.getBoundingClientRect().height + 'px', getComputedStyle(rl).backgroundColor]], bad: bad,
    tabs: document.getElementById('tabs').parentNode.id };
}"""

SNAP = """() => {
  function t(id) { return document.getElementById(id).textContent; }
  function rows(id, sel) { var o = [], n = document.getElementById(id).querySelectorAll(sel), i; for (i = 0; i < n.length; i++) { o.push(n[i].textContent); } return o; }
  var over = [], all = document.querySelectorAll('.val,.sub,.st,.dep,.mh,#rail-nav,.fix,.big,.hw,#sync,#wx-side div,#wx-temp,#pp-card,#pp-card div'), i, e;
  for (i = 0; i < all.length; i++) { e = all[i]; if (e.offsetParent && e.scrollWidth > e.clientWidth + 1) { over.push(e.id || e.className); } }
  var small = [], tg = document.querySelectorAll('.tab'), r;
  for (i = 0; i < tg.length; i++) { r = tg[i].getBoundingClientRect(); if (tg[i].offsetParent && (r.width < 44 || r.height < 43)) { small.push(tg[i].id); } }
  var views = ['desk', 'gland', 'mac'], clip = [];
  for (i = 0; i < views.length; i++) { e = document.getElementById('v-' + views[i]); if (e.scrollHeight > e.clientHeight) { clip.push(views[i]); } }
  return { usd: t('t-usd'), eur: t('t-eur'), pp: [t('pp-name'), t('pp-st'), t('pp-line'), t('pp-n'), t('pp-sub'), document.getElementById('pp-card').textContent], cffgone: !document.getElementById('m-cff') && !document.getElementById('cff-rows'),
    rail: t('rail-st'), ge: rows('rail-ge', '.dep'), ls: rows('rail-ls', '.dep'),
    wx: t('wx-st'), temp: t('wx-temp'), hilo: t('wx-hilo'), rain: t('wx-rain'), label: t('wx-label'),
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
    for v in ("desk", "gland", "mac"):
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
    check("live: FX with source", "FRANKFURTER" in s["usd"] and "FRANKFURTER" in s["eur"], (s["usd"], s["eur"]))
    gone = page.evaluate("() => { var ids = ['t-try', 't-spx', 'v-eneba', 'tab-eneba', 'm-eneba', 'en-try'], o = [], i; for (i = 0; i < ids.length; i++) { if (document.getElementById(ids[i])) { o.push(ids[i]); } } return [o, document.querySelectorAll('.tab').length, document.querySelectorAll('.tile').length, /eneba|s&p|\\bTRY\\b/i.test(document.body.textContent)]; }")
    check("removed: no ENEBA tab or view, no CHF/TRY or S&P 500 tile", gone == [[], 4, 2, False], gone)
    check("DESK: PIERCE & PIERCE status card, no train board", s["cffgone"] and s["pp"][0] == "Pierce & Pierce" and s["pp"][1] == "STATUS: OPERATIONAL" and s["pp"][2].endswith(".") and s["pp"][3].endswith("/ 06") and s["pp"][4] == "MERGERS & ACQUISITIONS" and "OPERATIONAL PROTOCOL" in s["pp"][5] and "358 EXCHANGE PLACE" in s["pp"][5], s["pp"])
    check("live: departures both directions with quai and minutes", "OPENDATA.CH" in s["rail"] and all("QUAI" in r and ("MIN" in r or "NOW" in r or "H" in r) for r in s["ge"] + s["ls"]) and len(s["ge"]) == 3 and len(s["ls"]) == 3, (s["ge"], s["ls"]))
    check("live: weather temp, high/low, rain 3h", "OPEN-METEO" in s["wx"] and "\u00b0" in s["temp"] and "HIGH" in s["hilo"] and "%" in s["rain"] and s["label"].strip() != "", (s["temp"], s["hilo"], s["rain"], s["label"]))
    FONT = "'12px JetBrains Mono'"
    fonts = page.evaluate("() => [document.fonts.check(" + FONT + "), document.fonts.check(" + FONT.replace("12px", "bold 12px") + "), getComputedStyle(document.body).fontFamily, getComputedStyle(document.getElementById('pp-line')).fontFamily]")
    check("theme: JetBrains Mono loaded, monospace stack on body and status card", fonts[0] and fonts[1] and all("JetBrains Mono" in f and "Courier New" in f and f.endswith("monospace") for f in fonts[2:]), fonts)
    bg = page.evaluate("() => [getComputedStyle(document.body).backgroundColor, getComputedStyle(document.body).color]")
    check("theme: bone white on black", bg == ["rgb(0, 0, 0)", "rgb(232, 228, 216)"], bg)
    flat = page.evaluate("() => { var n = document.querySelectorAll('#m-pp, #m-pp *'), bad = [], i, c; for (i = 0; i < n.length; i++) { c = getComputedStyle(n[i]); if (c.borderTopLeftRadius !== '0px' || c.opacity !== '1' || c.boxShadow !== 'none' || c.backgroundImage !== 'none' || (c.webkitBackdropFilter || 'none') !== 'none' || c.filter !== 'none') { bad.push(n[i].id || n[i].className); } } return bad; }")
    check("theme: status card flat, no radius, shadow, gradient, blur or transparency", flat == [], flat)
    pp = page.evaluate(CARD)
    check("card: 1px bone-white frame on black, serif small-caps name, live marker", pp["style"] == CARD_STYLE, pp["style"])
    check("card: nothing clipped or overlapping at 320x568", pp["bad"] == [] and pp["tabs"] == "app", pp)
    page.wait_for_function("document.getElementById('pp-line').textContent !== " + json.dumps(s["pp"][2]), timeout=25000)
    nxt = page.evaluate(SNAP)["pp"]
    check("DESK: focus line rotates, status unchanged", nxt[2] != s["pp"][2] and nxt[2].endswith(".") and nxt[1] == "STATUS: OPERATIONAL" and nxt[3][:2] != s["pp"][3][:2], nxt)
    check("clock: 60 ticks", s["ticks"] == 60)
    page.wait_for_timeout(1200)
    check("clock: second hand moves", page.evaluate(SNAP)["sh"] != s["sh"])
    views(page, "1-live")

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
    check("offline: every module shows cached data", all("OFFLINE \u00b7 CACHED" in s[k] for k in ("usd", "eur", "rail", "wx")), s["sync"])
    check("offline: departures and weather kept", "QUAI" in s["ge"][0] and "\u00b0" in s["temp"])
    check("offline: status card unaffected", s["pp"][1] == "STATUS: OPERATIONAL" and s["pp"][2].endswith("."), s["pp"])
    views(page, "4-offline")

    # 5. garbage payloads, nothing cached
    page.evaluate("() => { localStorage.clear(); }")
    page.unroute("**/*")
    page.route("**/*", lambda r: r.fulfill(status=200, body="<html>oops") if EXTERNAL(r.request.url) else r.continue_())
    page.reload()
    settle(page, "document.getElementById('sync').textContent.indexOf('OFFLINE') === 0", 90000)
    s = page.evaluate(SNAP); print(json.dumps(s, ensure_ascii=False))
    check("no data: every module says so", all("NO DATA" in s[k] for k in ("usd", "eur", "rail", "wx")))
    check("no data: placeholders", s["temp"] == "\u2013", s["temp"])
    views(page, "5-nodata")

    # 6. valid but odd payloads: no trains listed, stale FX rate
    page.unroute("**/*")
    page.route("**/transport.opendata.ch/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"stationboard":[]}'))
    page.route("**/api.frankfurter.dev/**", lambda r: r.fulfill(status=200, content_type="application/json",
               body=json.dumps({"base": "CHF", "date": time.strftime("%Y-%m-%d", time.gmtime(time.time() - 41 * 86400)), "rates": {"USD": 1.16, "EUR": 1.07}})))
    page.reload()
    settle(page, "document.getElementById('t-usd').textContent.indexOf('STALE') > -1 && document.getElementById('rail-st').textContent.indexOf('OPENDATA') > -1")
    s = page.evaluate(SNAP)
    check("stale FX rate flagged", any("STALE %dD" % d in s["usd"] and "STALE %dD" % d in s["eur"] for d in (40, 41)), s["usd"])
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
      function r2(q) { var b = document.querySelector(q).getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; }
      return { app: r('app'), clock: r('clockwrap'), tiles: r('tiles'), eur: r('t-eur'), pp: r('m-pp'), ge: r('rail-ge'), ls: r('rail-ls'), lsdir: r2('#rail-ge + .dir'), wx: r('m-wx'), wxst: r('wx-st'),
        refresh: r('tab-refresh'), view: r('v-' + v) };
    }"""
    pg = b.new_context(viewport={"width": 568, "height": 320}, device_scale_factor=2, has_touch=True, is_mobile=True).new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    settle(pg, "document.getElementById('sync').textContent.indexOf('ALL SOURCES OK') === 0")
    for v in ("desk", "gland", "mac"):
        pg.tap("#tab-" + v)
        pg.wait_for_timeout(150)
        s = pg.evaluate(SNAP); g = pg.evaluate(LAND, v)
        check("landscape: " + v + " view fits 568x320, no overflow", s["over"] == [] and s["clip"] == [] and s["small"] == [] and s["docW"] <= 568 and s["docH"] <= 320,
              (s["over"], s["clip"], s["small"], s["docW"], s["docH"]))
        check("landscape: " + v + " spans the full width", g["app"][0] == 0 and g["app"][2] == 568 and g["refresh"][2] == 568 and g["refresh"][3] == 320, (g["app"], g["refresh"]))
        if v == "desk":
            check("landscape: clock left, tiles over the status card to the right edge", g["clock"][2] <= g["tiles"][0] and g["tiles"][2] == 568 and g["eur"][2] == 568 and g["clock"][2] <= g["pp"][0] and g["pp"][2] == 568 and g["pp"][1] >= g["eur"][3] and g["pp"][3] <= g["view"][3], g)
        if v == "desk":
            pp = pg.evaluate(CARD)
            check("landscape: card framed, nothing clipped or overlapping", pp["style"] == CARD_STYLE and pp["bad"] == [], pp)
        if v == "gland":
            check("landscape: both directions the same width, rows under their headers", g["ge"][2] - g["ge"][0] == g["ls"][2] - g["ls"][0] and g["ls"][0] == g["lsdir"][0] and g["ls"][2] == 556 and g["ge"][0] == 12, g)
            check("landscape: directions side by side, weather below", g["ge"][1] == g["ls"][1] and g["ge"][2] + 12 <= g["ls"][0] and g["ls"][2] <= 568 and g["wx"][1] >= max(g["ge"][3], g["ls"][3]) and g["wx"][3] <= g["view"][3], g)
        pg.screenshot(path=os.path.join(OUT, "8-landscape-" + v + ".png"))

    # 9. Mac hardware monitor: live values, partial payload, dropped connection, garbage; the other modules keep working
    MAC = """() => {
      function t(id) { return document.getElementById(id).textContent; }
      function w(id) { return document.getElementById(id).style.width; }
      return { cpu: t('mac-cpu'), ram: t('mac-ram'), bat: t('mac-bat'), pow: t('mac-pow'), st: t('mac-st'), cls: document.getElementById('mac-st').className,
        bars: [w('mac-cpu-bar'), w('mac-ram-bar'), w('mac-bat-bar')], host: t('mac-host'), sync: t('sync'), usd: t('t-usd') };
    }"""
    def mac_wait(pg, cond):
        pg.wait_for_function("(function () { var s = document.getElementById('mac-st').textContent, c = document.getElementById('mac-cpu').textContent; return " + cond + "; }())", timeout=15000)
    pg = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, has_touch=True, is_mobile=True).new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    hits = []
    payload = {"body": '{"cpu":12.5,"ram":45.2,"battery":90,"plugged":true}'}
    def mac_route(r):
        hits.append(time.time())
        if payload["body"] is None:
            r.abort()
        else:
            r.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=payload["body"])
    pg.route("http://192.168.1.186:8080/**", mac_route)
    pg.goto(URL)
    settle(pg, "document.getElementById('sync').textContent.indexOf('ALL SOURCES OK') === 0")
    pg.wait_for_timeout(3000)
    check("mac: no polling while the MAC view is hidden", hits == [], len(hits))
    pg.tap("#tab-mac")
    mac_wait(pg, "s.indexOf('LIVE') === 0")
    m = pg.evaluate(MAC)
    check("mac: CPU, RAM, battery, power shown", (m["cpu"], m["ram"], m["bat"], m["pow"]) == ("12.5%", "45.2%", "90%", "PLUGGED IN") and m["bars"] == ["13%", "45%", "90%"] and "live" in m["cls"] and m["host"] == "192.168.1.186:8080", m)
    pg.screenshot(path=os.path.join(OUT, "9-mac-live.png"))
    n = len(hits); pg.wait_for_timeout(10000)
    gaps = [round(hits[i + 1] - hits[i], 1) for i in range(n, len(hits) - 1)]
    check("mac: polled every 2 to 3 s", len(gaps) >= 3 and all(2.0 <= g <= 3.0 for g in gaps), gaps)
    payload["body"] = '{"cpu":0,"ram":100,"battery":null,"plugged":false}'
    mac_wait(pg, "c === '0.0%'")
    m = pg.evaluate(MAC)
    check("mac: 0 % load and missing battery handled", (m["cpu"], m["ram"], m["bat"], m["pow"]) == ("0.0%", "100.0%", "--", "ON BATTERY") and m["bars"] == ["0%", "100%", "0%"], m)
    payload["body"] = '{"cpu":7.25,"ram":61}'
    mac_wait(pg, "c === '7.3%' || c === '7.2%'")
    m = pg.evaluate(MAC)
    check("mac: battery and power optional", (m["ram"], m["bat"], m["pow"]) == ("61.0%", "--", "--"), m)
    payload["body"] = None
    mac_wait(pg, "s.indexOf('OFFLINE') === 0")
    m = pg.evaluate(MAC)
    check("mac: dropped connection shows OFFLINE and --", (m["cpu"], m["ram"], m["bat"], m["pow"]) == ("--", "--", "--", "--") and "LAST OK" in m["st"] and "fail" in m["cls"] and m["bars"] == ["0%", "0%", "0%"], m)
    check("mac: other sources unaffected by the Mac being offline", m["sync"].startswith("ALL SOURCES OK") and "FRANKFURTER" in m["usd"], m["sync"])
    views(pg, "9-mac-offline")
    pg.tap("#tab-mac")
    payload["body"] = '{"cpu":12.5,"ram":45.2,"battery":90,"plugged":true}'
    mac_wait(pg, "s.indexOf('LIVE') === 0")
    check("mac: recovers when the Mac answers again", pg.evaluate(MAC)["cpu"] == "12.5%")
    for bad in ('<html>oops', '{"cpu":"x","ram":null}', '{"cpu":250,"ram":40}', 'null', '[]'):
        payload["body"] = bad
        mac_wait(pg, "s.indexOf('OFFLINE') === 0")
        check("mac: bad payload " + bad + " shows OFFLINE", pg.evaluate(MAC)["cpu"] == "--")
        payload["body"] = '{"cpu":12.5,"ram":45.2,"battery":90,"plugged":true}'
        mac_wait(pg, "s.indexOf('LIVE') === 0")
    pg.set_viewport_size({"width": 568, "height": 320})
    pg.wait_for_timeout(300)
    s = pg.evaluate(SNAP)
    check("mac: landscape view fits 568x320, no overflow", s["over"] == [] and s["clip"] == [] and s["small"] == [] and s["docW"] <= 568 and s["docH"] <= 320, (s["over"], s["clip"], s["small"], s["docW"], s["docH"]))
    pg.screenshot(path=os.path.join(OUT, "9-mac-landscape.png"))

    # 10. look-ahead pager on the GLAND view: mocked timetable, one train every 10 min for 6 h, alternating directions
    T0 = int(time.time() // 60 * 60) + 300
    TRAINS = [{"to": "Gen\u00e8ve" if i % 2 == 0 else "Lausanne", "category": "RE", "number": str(33 + i),
               "stop": {"departureTimestamp": T0 + i * 600, "delay": 4 if i == 1 else 0, "platform": "1" if i % 2 == 0 else "2", "prognosis": {"platform": "3" if i == 1 else None}},
               "passList": [{"station": {"id": "8501031"}}, {"station": {"id": "8501008" if i % 2 == 0 else "8501120"}}]} for i in range(36)]
    asked = []
    def board(r):
        q = parse_qs(urlparse(r.request.url).query)
        dt = q.get("datetime", [""])[0]
        asked.append(dt)
        if dt:
            t = time.mktime(time.strptime(dt, "%Y-%m-%d %H:%M"))
            out = [x for x in TRAINS if x["stop"]["departureTimestamp"] >= t][:30]
        else:
            out = TRAINS[:12]
        r.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps({"stationboard": out}))
    NAV = """() => {
      function t(id) { return document.getElementById(id).textContent; }
      function shown(id) { return document.getElementById(id).offsetWidth > 0; }
      function times(id) { var o = [], n = document.getElementById(id).querySelectorAll('.dt'), i; for (i = 0; i < n.length; i++) { o.push(n[i].textContent); } return o; }
      var v = document.getElementById('v-gland'), nb = document.querySelectorAll('.nb'), i, cs, flat = true;
      for (i = 0; i < nb.length; i++) { cs = getComputedStyle(nb[i]); if (cs.borderTopLeftRadius !== '0px' || cs.borderTopWidth !== '1px' || cs.opacity !== '1') { flat = false; } }
      cs = getComputedStyle(document.getElementById('rail-later'));
      return { pg: t('rail-pg').replace(/\u00a0/g, ''), now: shown('rail-now'), early: shown('rail-early'), later: document.getElementById('rail-later').className,
        ge: times('rail-ge'), ls: times('rail-ls'), to: document.querySelector('#rail-ls .dd').textContent, st: t('rail-st'),
        clip: v.scrollHeight > v.clientHeight, navW: document.getElementById('rail-nav').scrollWidth <= document.getElementById('rail-nav').clientWidth,
        stFits: document.getElementById('rail-st').scrollWidth <= document.getElementById('rail-st').clientWidth + 1,
        flat: flat, border: cs.borderTopColor, bg: cs.backgroundColor, docW: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight };
    }"""
    def hm(i):
        return time.strftime("%H:%M", time.localtime(T0 + i * 600))
    for name, vp in (("10-ahead", (320, 568)), ("10-ahead-landscape", (568, 320))):
        del asked[:]
        pg = b.new_context(viewport={"width": vp[0], "height": vp[1]}, device_scale_factor=2, has_touch=True, is_mobile=True).new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.route("**/transport.opendata.ch/**", board)
        pg.goto(URL)
        settle(pg, "document.getElementById('rail-st').textContent.indexOf('OPENDATA') > -1")
        pg.tap("#tab-gland")
        n = pg.evaluate(NAV)
        check(name + ": live board shows only LATER", n["pg"] == "" and not n["now"] and not n["early"] and n["later"] == "nb" and n["ge"] == [hm(0), hm(2), hm(4)] and n["ls"] == [hm(1), hm(3), hm(5)], n)
        check(name + ": flat 1px #E8E4D8 frame on black", n["flat"] and n["border"] == "rgb(232, 228, 216)" and n["bg"] == "rgb(0, 0, 0)", (n["border"], n["bg"]))
        pg.tap("#rail-later")
        pg.wait_for_function("document.getElementById('rail-pg').textContent.indexOf('4') > -1")
        n = pg.evaluate(NAV)
        check(name + ": LATER shows trains 4-6 of each direction", n["pg"] == "TRAINS 4\u20136" and n["now"] and n["early"] and n["ge"] == [hm(6), hm(8), hm(10)] and n["ls"] == [hm(7), hm(9), hm(11)], n)
        check(name + ": pager fits while browsing", not n["clip"] and n["navW"] and n["stFits"] and n["docW"] <= vp[0] and n["docH"] <= vp[1], n)
        pg.screenshot(path=os.path.join(OUT, name + ".png"))
        pg.wait_for_function("document.getElementById('rail-later').className === 'nb'")
        for k in range(2, 6):
            pg.tap("#rail-later")
            pg.wait_for_timeout(400)
        n = pg.evaluate(NAV)
        check(name + ": later pages are loaded past the live board, to the last train", n["pg"] == "TRAINS 16\u201318" and n["ge"] == [hm(30), hm(32), hm(34)] and n["ls"] == [hm(31), hm(33), hm(35)] and n["later"] == "nb off" and any(asked), (n, asked))
        pg.tap("#rail-later")
        pg.wait_for_timeout(200)
        check(name + ": LATER is inert at the end", pg.evaluate(NAV)["pg"] == "TRAINS 16\u201318")
        pg.tap("#rail-early")
        pg.wait_for_timeout(200)
        n = pg.evaluate(NAV)
        check(name + ": EARLIER steps back one page", n["pg"] == "TRAINS 13\u201315" and n["ge"] == [hm(24), hm(26), hm(28)] and n["later"] == "nb", n)
        pg.tap("#rail-now")
        pg.wait_for_timeout(200)
        n = pg.evaluate(NAV)
        check(name + ": NOW returns to the live board", n["pg"] == "" and not n["now"] and not n["early"] and n["ge"] == [hm(0), hm(2), hm(4)], n)
    pg.tap("#rail-later")
    pg.wait_for_timeout(200)
    check("ahead: browsing before the idle timeout", pg.evaluate(NAV)["pg"] == "TRAINS 4\u20136")
    pg.wait_for_function("document.getElementById('rail-pg').textContent.indexOf('TRAINS') < 0", timeout=70000)
    n = pg.evaluate(NAV)
    check("ahead: returns to the live board after 45 s without a tap", not n["now"] and n["ge"][0] == hm(0), n)

    check("no JS errors", errs == [], errs)
    b.close()

srv.shutdown()
print("FAILED: %s" % fails if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
