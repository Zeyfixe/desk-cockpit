/* Desk Cockpit. Strict ES5 for iOS 10 Safari: var only, XMLHttpRequest, no ES6+ APIs. */
(function () {
  'use strict';

  var FX_REFRESH_MS = 15 * 60 * 1000;
  var SPX_REFRESH_MS = 5 * 60 * 1000;
  var XHR_TIMEOUT_MS = 12000;
  var FX_STALE_MS = 4 * 24 * 3600 * 1000;
  var SPX_STALE_MS = 4 * 24 * 3600 * 1000;
  var DAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
  var MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];

  function $(id) { return document.getElementById(id); }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function num(v) { return typeof v === 'number' && isFinite(v) && v > 0; }

  function fmt(v, dec) {
    var s = v.toFixed(dec).split('.');
    var out = '';
    var i;
    for (i = 0; i < s[0].length; i++) {
      if (i > 0 && (s[0].length - i) % 3 === 0) { out += '\u2009'; }
      out += s[0].charAt(i);
    }
    return s.length > 1 ? out + '.' + s[1] : out;
  }

  function store(key, obj) {
    try { window.localStorage.setItem(key, JSON.stringify(obj)); } catch (e) {}
  }
  function load(key) {
    try { return JSON.parse(window.localStorage.getItem(key)); } catch (e) { return null; }
  }

  function getJSON(url, ok, fail) {
    var xhr;
    var done = false;
    function finish(data) {
      if (done) { return; }
      done = true;
      if (data) { ok(data); } else { fail(); }
    }
    try {
      xhr = new XMLHttpRequest();
      xhr.open('GET', url, true);
      xhr.timeout = XHR_TIMEOUT_MS;
      xhr.onreadystatechange = function () {
        var data = null;
        if (xhr.readyState !== 4) { return; }
        if (xhr.status >= 200 && xhr.status < 300) {
          try { data = JSON.parse(xhr.responseText); } catch (e) { data = null; }
        }
        finish(data);
      };
      xhr.onerror = function () { finish(null); };
      xhr.ontimeout = function () { finish(null); };
      xhr.send(null);
    } catch (e) {
      finish(null);
    }
  }

  /* ---------- clock ---------- */

  function buildTicks() {
    var g = $('ticks');
    var ns = 'http://www.w3.org/2000/svg';
    var i, r, big;
    for (i = 0; i < 60; i++) {
      big = i % 5 === 0;
      r = document.createElementNS(ns, 'rect');
      r.setAttribute('x', big ? '96.6' : '99.2');
      r.setAttribute('y', '6');
      r.setAttribute('width', big ? '6.8' : '1.6');
      r.setAttribute('height', big ? '23' : '7');
      r.setAttribute('fill', '#000');
      r.setAttribute('transform', 'rotate(' + (i * 6) + ' 100 100)');
      g.appendChild(r);
    }
  }

  var lastMinute = -1;

  function rot(id, deg) {
    $(id).setAttribute('transform', 'rotate(' + deg.toFixed(2) + ' 100 100)');
  }

  /* SBB behaviour: the second hand sweeps the dial in 58.5 s, waits at 12, then the minute hand jumps. */
  function tick() {
    var d = new Date();
    var ms = d.getSeconds() * 1000 + d.getMilliseconds();
    var m = d.getMinutes();
    var h = d.getHours();
    rot('sh', Math.min(ms / 58500, 1) * 360);
    if (m !== lastMinute) {
      lastMinute = m;
      rot('mh', m * 6);
      rot('hh', (h % 12) * 30 + m * 0.5);
      $('digital').firstChild.nodeValue = pad(h) + ':' + pad(m);
      $('date').firstChild.nodeValue = DAYS[d.getDay()] + ' ' + pad(d.getDate()) + ' ' + MONTHS[d.getMonth()] + ' ' + d.getFullYear();
      renderAll();
    }
  }

  function startClock() {
    var raf = window.requestAnimationFrame || window.webkitRequestAnimationFrame;
    function loop() {
      tick();
      raf(loop);
    }
    buildTicks();
    tick();
    if (raf) { raf(loop); } else { window.setInterval(tick, 100); }
  }

  /* ---------- data ---------- */

  /* Each source maps its payload to { usd, eur, try_ (units per 1 CHF), t (ms, time of the rate) }. */
  var FX_SOURCES = [
    {
      name: 'FRANKFURTER',
      url: 'https://api.frankfurter.dev/v1/latest?base=CHF&symbols=USD,EUR,TRY',
      parse: function (j) {
        return { usd: j.rates.USD, eur: j.rates.EUR, try_: j.rates.TRY, t: Date.parse(j.date + 'T15:00:00Z') };
      }
    },
    {
      name: 'OPEN.ER-API',
      url: 'https://open.er-api.com/v6/latest/CHF',
      parse: function (j) {
        return { usd: j.rates.USD, eur: j.rates.EUR, try_: j.rates.TRY, t: j.time_last_update_unix * 1000 };
      }
    },
    {
      name: 'CURRENCY-API',
      url: 'https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/chf.min.json',
      parse: function (j) {
        return { usd: j.chf.usd, eur: j.chf.eur, try_: j.chf['try'], t: Date.parse(j.date + 'T00:00:00Z') };
      }
    }
  ];

  var SPX_SOURCE = { name: 'YAHOO/REPO', url: 'data/spx.json' };

  /* state.x = { data, src, got (ms of last successful request), failed (last attempt failed), busy } */
  var state = { fx: load('dc.fx') || {}, spx: load('dc.spx') || {} };
  state.fx.busy = false;
  state.spx.busy = false;

  function fetchFx(i) {
    var s;
    if (i === 0) {
      if (state.fx.busy) { return; }
      state.fx.busy = true;
    }
    if (i >= FX_SOURCES.length) {
      state.fx.busy = false;
      state.fx.failed = true;
      renderAll();
      return;
    }
    s = FX_SOURCES[i];
    getJSON(s.url, function (j) {
      var d = null;
      try { d = s.parse(j); } catch (e) { d = null; }
      if (!d || !num(d.usd) || !num(d.eur) || !num(d.try_) || !num(d.t)) {
        fetchFx(i + 1);
        return;
      }
      state.fx = { data: d, src: s.name, got: new Date().getTime(), failed: false, busy: false };
      store('dc.fx', state.fx);
      renderAll();
    }, function () {
      fetchFx(i + 1);
    });
  }

  function fetchSpx() {
    if (state.spx.busy) { return; }
    state.spx.busy = true;
    getJSON(SPX_SOURCE.url + '?t=' + new Date().getTime(), function (j) {
      if (!j || !num(j.price) || !num(j.marketTime)) {
        state.spx.busy = false;
        state.spx.failed = true;
        renderAll();
        return;
      }
      state.spx = {
        data: { price: j.price, prev: num(j.previousClose) ? j.previousClose : 0, t: j.marketTime * 1000 },
        src: SPX_SOURCE.name, got: new Date().getTime(), failed: false, busy: false
      };
      store('dc.spx', state.spx);
      renderAll();
    }, function () {
      state.spx.busy = false;
      state.spx.failed = true;
      renderAll();
    });
  }

  /* ---------- render ---------- */

  function age(t) {
    var m = Math.floor((new Date().getTime() - t) / 60000);
    if (m < 1) { return 'NOW'; }
    if (m < 60) { return m + 'M'; }
    if (m < 48 * 60) { return Math.floor(m / 60) + 'H'; }
    return Math.floor(m / 1440) + 'D';
  }

  function stamp(t) {
    var d = new Date(t);
    return pad(d.getDate()) + ' ' + MONTHS[d.getMonth()] + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
  }

  function setTile(id, val, sub, subDown, cls, status) {
    var el = $(id);
    var kids = el.children;
    el.className = (el.className.indexOf(' r') > -1 ? 'tile r ' : 'tile ') + cls;
    kids[1].firstChild.nodeValue = val;
    kids[2].firstChild.nodeValue = sub || '\u00a0';
    kids[2].className = subDown ? 'sub dn' : 'sub';
    kids[3].lastChild.firstChild.nodeValue = status;
  }

  /* LIVE: last request ok and data recent. STALE: data older than limit. CACHED: last request failed, showing saved data. */
  function status(s, staleMs) {
    var d = s.data;
    if (!d) {
      if (s.failed) { return { cls: 'fail', txt: 'NO DATA \u00b7 SOURCES DOWN' }; }
      return { cls: '', txt: 'LOADING' };
    }
    if (s.failed) { return { cls: 'fail', txt: 'OFFLINE \u00b7 CACHED ' + age(s.got) }; }
    if (new Date().getTime() - d.t > staleMs) { return { cls: 'stale', txt: 'STALE ' + age(d.t) + ' \u00b7 ' + s.src }; }
    return { cls: 'live', txt: s.src + ' \u00b7 ' + age(d.t) };
  }

  function renderAll() {
    var fx = state.fx;
    var spx = state.spx;
    var st = status(fx, FX_STALE_MS);
    var d = fx.data;
    var chg, sync, worst;
    if (d) {
      setTile('t-usd', (1 / d.usd).toFixed(4), '1 CHF = ' + d.usd.toFixed(4) + ' USD', false, st.cls, st.txt);
      setTile('t-eur', (1 / d.eur).toFixed(4), '1 CHF = ' + d.eur.toFixed(4) + ' EUR', false, st.cls, st.txt);
      setTile('t-try', d.try_.toFixed(2), '100 TRY = ' + (100 / d.try_).toFixed(2) + ' CHF', false, st.cls, st.txt);
    } else {
      setTile('t-usd', '\u2013', '', false, st.cls, st.txt);
      setTile('t-eur', '\u2013', '', false, st.cls, st.txt);
      setTile('t-try', '\u2013', '', false, st.cls, st.txt);
    }

    st = status(spx, SPX_STALE_MS);
    d = spx.data;
    if (d) {
      chg = d.prev ? (d.price - d.prev) / d.prev * 100 : null;
      setTile('t-spx', fmt(d.price, 2),
        chg === null ? stamp(d.t) : (chg >= 0 ? '+' : '\u2212') + Math.abs(chg).toFixed(2) + '% \u00b7 ' + stamp(d.t),
        chg !== null && chg < 0, st.cls, st.txt);
    } else {
      setTile('t-spx', '\u2013', '', false, st.cls, st.txt);
    }

    sync = Math.max(fx.got || 0, spx.got || 0);
    worst = fx.failed || spx.failed;
    $('foot').className = worst ? 'err' : '';
    $('sync').firstChild.nodeValue = (fx.busy || spx.busy) ? 'SYNCING\u2026'
      : (worst ? (fx.failed && spx.failed ? 'OFFLINE' : 'PARTIAL') + (sync ? ' \u00b7 LAST ' + stamp(sync) : '')
        : (sync ? 'SYNC ' + stamp(sync) : 'SYNC \u2013'));
  }

  /* ---------- wiring ---------- */

  function refresh() {
    fetchFx(0);
    fetchSpx();
    renderAll();
  }

  function tappable(el) {
    var moved = false;
    var touched = 0;
    el.addEventListener('touchstart', function () {
      moved = false;
      el.className += ' on';
    }, false);
    el.addEventListener('touchmove', function () { moved = true; }, false);
    function off() { el.className = el.className.replace(/ on/g, ''); }
    el.addEventListener('touchcancel', off, false);
    el.addEventListener('touchend', function () {
      off();
      if (!moved) {
        touched = new Date().getTime();
        refresh();
      }
    }, false);
    el.addEventListener('click', function () {
      if (new Date().getTime() - touched > 700) { refresh(); }
    }, false);
  }

  function init() {
    var ids = ['t-usd', 't-eur', 't-try', 't-spx', 'foot'];
    var i;
    startClock();
    for (i = 0; i < ids.length; i++) { tappable($(ids[i])); }
    refresh();
    window.setInterval(function () { fetchFx(0); }, FX_REFRESH_MS);
    window.setInterval(fetchSpx, SPX_REFRESH_MS);
    window.addEventListener('online', refresh, false);
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) { refresh(); }
    }, false);
  }

  init();
}());
