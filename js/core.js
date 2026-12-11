/* Desk Cockpit core. Strict ES5 for iOS 10 Safari: var only, XMLHttpRequest, no ES6+ APIs. */
var DC = (function () {
  'use strict';

  var DAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
  var MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
  var XHR_TIMEOUT_MS = 12000;
  var modules = [];

  function $(id) { return document.getElementById(id); }
  function now() { return new Date().getTime(); }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function num(v) { return typeof v === 'number' && isFinite(v) && v > 0; }
  function text(el, s) { el.textContent = s === '' ? '\u00a0' : s; }

  function el(tag, cls, parent) {
    var e = document.createElement(tag);
    if (cls) { e.className = cls; }
    e.appendChild(document.createTextNode('\u00a0'));
    if (parent) { parent.appendChild(e); }
    return e;
  }

  function fmt(v, dec) {
    var s = Math.abs(v).toFixed(dec).split('.');
    var out = '';
    var i;
    for (i = 0; i < s[0].length; i++) {
      if (i > 0 && (s[0].length - i) % 3 === 0) { out += ' '; }
      out += s[0].charAt(i);
    }
    return (v < 0 ? '\u2212' : '') + (s.length > 1 ? out + '.' + s[1] : out);
  }

  function store(key, obj) {
    try { window.localStorage.setItem(key, JSON.stringify(obj)); } catch (e) {}
  }
  function load(key) {
    try { return JSON.parse(window.localStorage.getItem(key)); } catch (e) { return null; }
  }

  function getJSON(url, ok, fail, timeoutMs) {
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
      xhr.timeout = timeoutMs || XHR_TIMEOUT_MS;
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

  function age(t) {
    var m = Math.floor((now() - t) / 60000);
    if (m < 1) { return 'NOW'; }
    if (m < 60) { return m + 'M'; }
    if (m < 48 * 60) { return Math.floor(m / 60) + 'H'; }
    return Math.floor(m / 1440) + 'D';
  }

  function hm(t) {
    var d = new Date(t);
    return pad(d.getHours()) + ':' + pad(d.getMinutes());
  }
  function dayLabel(t) {
    var d = new Date(t);
    return DAYS[d.getDay()] + ' ' + pad(d.getDate()) + ' ' + MONTHS[d.getMonth()];
  }
  function stamp(t) {
    var d = new Date(t);
    return pad(d.getDate()) + ' ' + MONTHS[d.getMonth()] + ' ' + hm(t);
  }

  /* A module is { key, every (ms), staleMs, state, pull(), render() }.
     state = { data (with .t = time of the data, ms), src, got (ms of last good request), failed, busy }.
     LIVE: last request ok and data recent. STALE: data older than staleMs.
     CACHED: last request failed, saved data shown. NO DATA: failed and nothing saved. */
  function status(m) {
    var s = m.state;
    var d = s.data;
    if (!d) {
      if (s.failed) { return { cls: 'fail', txt: 'NO DATA \u00b7 SOURCE DOWN' }; }
      return { cls: '', txt: 'LOADING' };
    }
    if (s.failed) { return { cls: 'fail', txt: 'OFFLINE \u00b7 CACHED ' + age(s.got) }; }
    if (now() - d.t > m.staleMs) { return { cls: 'stale', txt: 'STALE ' + age(d.t) + ' \u00b7 ' + s.src }; }
    return { cls: 'live', txt: s.src + ' \u00b7 ' + age(d.t) };
  }

  /* node is a status line holding a marker element and a text span. */
  function setStatus(node, m) {
    var st = status(m);
    node.className = node.className.replace(/ (live|stale|fail)/g, '') + (st.cls ? ' ' + st.cls : '');
    text(node.lastChild, st.txt);
    return st;
  }

  function register(m) {
    var saved = load('dc.' + m.key);
    m.state = saved && saved.data ? saved : {};
    m.state.busy = false;
    modules.push(m);
    return m;
  }

  function begin(m) {
    if (m.state.busy) { return false; }
    m.state.busy = true;
    return true;
  }
  function succeed(m, data, src) {
    m.state = { data: data, src: src, got: now(), failed: false, busy: false };
    store('dc.' + m.key, m.state);
    renderAll();
  }
  function failed(m) {
    m.state.busy = false;
    m.state.failed = true;
    renderAll();
  }

  function renderSync() {
    var busy = false;
    var bad = 0;
    var last = 0;
    var i, s;
    for (i = 0; i < modules.length; i++) {
      s = modules[i].state;
      if (s.busy) { busy = true; }
      if (s.failed) { bad++; }
      if (s.got > last) { last = s.got; }
    }
    $('sync').className = bad ? 'err' : '';
    text($('sync'), busy ? 'SYNCING\u2026'
      : (bad ? (bad === modules.length ? 'OFFLINE' : bad + '/' + modules.length + ' SOURCES DOWN') + (last ? ' \u00b7 LAST OK ' + stamp(last) : '')
        : (last ? 'ALL SOURCES OK \u00b7 ' + stamp(last) : 'SYNC \u2013')));
  }

  function renderAll() {
    var i;
    for (i = 0; i < modules.length; i++) {
      try { modules[i].render(); } catch (e) {}
    }
    renderSync();
  }

  function refresh() {
    var i;
    for (i = 0; i < modules.length; i++) { modules[i].pull(); }
    renderAll();
  }

  function every(m) {
    window.setInterval(function () { m.pull(); renderAll(); }, m.every);
  }

  function start() {
    var i;
    for (i = 0; i < modules.length; i++) { every(modules[i]); }
    refresh();
    window.setInterval(renderAll, 15000);
    window.addEventListener('online', refresh, false);
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) { refresh(); }
    }, false);
  }

  /* Tap with pressed state; avoids the 300 ms click delay and double firing. */
  function tap(node, fn) {
    var moved = false;
    var touched = 0;
    function off() { node.className = node.className.replace(/ on/g, ''); }
    node.addEventListener('touchstart', function () {
      moved = false;
      node.className += ' on';
    }, false);
    node.addEventListener('touchmove', function () { moved = true; }, false);
    node.addEventListener('touchcancel', off, false);
    node.addEventListener('touchend', function () {
      off();
      if (!moved) {
        touched = now();
        fn();
      }
    }, false);
    node.addEventListener('click', function () {
      if (now() - touched > 700) { fn(); }
    }, false);
  }

  return {
    $: $, now: now, pad: pad, num: num, text: text, el: el, fmt: fmt, store: store, load: load,
    getJSON: getJSON, age: age, hm: hm, dayLabel: dayLabel, stamp: stamp,
    status: status, setStatus: setStatus, register: register, begin: begin, succeed: succeed, failed: failed,
    renderAll: renderAll, refresh: refresh, start: start, tap: tap
  };
}());
