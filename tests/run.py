#!/usr/bin/env python3
"""Layout and failure-state tests in Playwright WebKit at 320x568.
ES5 syntax and API use are checked statically by tests/check_es5.sh."""
import http.server, os, socketserver, sys, threading, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "tests", "out")
os.makedirs(OUT, exist_ok=True)
STRIP = "window.__errs=[];window.onerror=function(m){window.__errs.push(String(m));};"
fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (" " + str(detail) if detail else ""))
    if not cond: fails.append(name)

def tiles(page):
    return page.evaluate("""() => { var o={}; var ids=['t-usd','t-eur','t-try','t-spx'];
      for (var i=0;i<ids.length;i++){var e=document.getElementById(ids[i]);
        o[ids[i]]={cls:e.className,val:e.children[1].textContent,sub:e.children[2].textContent,st:e.children[3].textContent,
                   w:e.offsetWidth,h:e.offsetHeight,over:e.children[1].scrollWidth>e.children[1].clientWidth||e.children[3].scrollWidth>e.children[3].clientWidth};}
      o.foot=document.getElementById('sync').textContent; o.footH=document.getElementById('foot').offsetHeight;
      o.docH=document.documentElement.scrollHeight; o.docW=document.documentElement.scrollWidth; o.errs=window.__errs;
      o.sh=document.getElementById('sh').getAttribute('transform'); o.ticks=document.getElementById('ticks').childNodes.length;
      return o; }""")

Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
Handler.log_message = lambda *a: None
srv = socketserver.TCPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:%d/" % srv.server_address[1]

with sync_playwright() as p:
    b = p.webkit.launch()
    ctx = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, has_touch=True, is_mobile=True)
    ctx.add_init_script(STRIP)
    page = ctx.new_page()

    # 1. live
    page.goto(URL); page.wait_for_function("document.getElementById('t-usd').className.indexOf('live')>-1 && document.getElementById('t-spx').className.indexOf('tile r ')===0 && document.getElementById('t-spx').children[1].textContent.length>2", timeout=30000)
    t = tiles(page); print(t)
    check("no JS errors", t["errs"] == [], t["errs"])
    check("fits 320x568 without scrolling", t["docH"] <= 568 and t["docW"] <= 320, (t["docW"], t["docH"]))
    check("touch targets >= 44px", all(t[k]["h"] >= 44 and t[k]["w"] >= 44 for k in ("t-usd","t-eur","t-try","t-spx")) and t["footH"] >= 44)
    check("no text overflow in tiles", not any(t[k]["over"] for k in ("t-usd","t-eur","t-try","t-spx")))
    check("FX values plausible", 0.5 < float(t["t-usd"]["val"]) < 1.5 and 0.5 < float(t["t-eur"]["val"]) < 1.5 and 5 < float(t["t-try"]["val"]) < 500)
    check("FX source shown", "FRANKFURTER" in t["t-usd"]["st"], t["t-usd"]["st"])
    check("S&P shown with source", "YAHOO" in t["t-spx"]["st"] or "STALE" in t["t-spx"]["st"], t["t-spx"]["st"])
    check("clock has 60 ticks and moving second hand", t["ticks"] == 60)
    page.wait_for_timeout(1200)
    check("second hand moved", tiles(page)["sh"] != t["sh"])
    page.screenshot(path=os.path.join(OUT, "1-live.png"))

    # 2. primary FX down -> fallback source
    page.route("**/api.frankfurter.dev/**", lambda r: r.abort())
    page.tap("#foot"); page.wait_for_function("document.getElementById('t-usd').children[3].textContent.indexOf('OPEN.ER-API')>-1", timeout=30000)
    check("falls back to second FX source", True)
    page.screenshot(path=os.path.join(OUT, "2-fallback.png"))

    # 3. everything down, cache present
    page.route("**/*", lambda r: r.abort() if ("spx.json" in r.request.url or not r.request.url.startswith(URL)) else r.continue_())
    page.reload(); page.wait_for_function("document.getElementById('t-usd').className.indexOf('fail')>-1 && document.getElementById('t-spx').className.indexOf('fail')>-1", timeout=60000)
    t = tiles(page); print(t)
    check("offline keeps cached values", "CACHED" in t["t-usd"]["st"] and t["t-usd"]["val"] != "\u2013" and "CACHED" in t["t-spx"]["st"])
    check("footer reports offline", "OFFLINE" in t["foot"], t["foot"])
    check("no overflow offline", not any(t[k]["over"] for k in ("t-usd","t-eur","t-try","t-spx")))
    page.screenshot(path=os.path.join(OUT, "3-offline-cached.png"))

    # 4. everything down, no cache; garbage payloads
    page.evaluate("() => { localStorage.clear(); }")
    page.unroute("**/*")
    page.route("**/*", lambda r: r.fulfill(status=200, body="<html>oops") if ("spx.json" in r.request.url or not r.request.url.startswith(URL)) else r.continue_())
    page.reload(); page.wait_for_function("document.getElementById('t-usd').className.indexOf('fail')>-1 && document.getElementById('t-spx').className.indexOf('fail')>-1", timeout=60000)
    t = tiles(page); print(t)
    check("no data state on bad payloads", "NO DATA" in t["t-usd"]["st"] and t["t-usd"]["val"] == "\u2013" and t["errs"] == [])
    check("clock still runs with no data", t["ticks"] == 60)
    page.screenshot(path=os.path.join(OUT, "4-no-data.png"))

    # 5. stale data
    page.unroute("**/*")
    page.route("**/data/spx.json*", lambda r: r.fulfill(status=200, content_type="application/json", body='{"price":7000.1,"previousClose":6900,"marketTime":%d}' % (__import__("time").time() - 40*86400)))
    page.reload(); page.wait_for_function("document.getElementById('t-spx').className.indexOf('stale')>-1", timeout=30000)
    t = tiles(page)
    check("stale S&P flagged", "STALE" in t["t-spx"]["st"] and not t["t-spx"]["over"], t["t-spx"]["st"])
    page.screenshot(path=os.path.join(OUT, "5-stale.png"))
    b.close()

srv.shutdown()
print("FAILED: %s" % fails if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
