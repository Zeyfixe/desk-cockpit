/* Departures at Gland station (transport.opendata.ch): next trains calling at Geneve and at Lausanne.
   LATER / EARLIER page through the following trains, three per direction; NOW (or 45 s without a tap) returns to the live board.
   The DESK view lists the next three departures of either direction off the same request. */
(function () {
  'use strict';

  var DIRS = [
    { key: 'ge', id: '8501008' },
    { key: 'ls', id: '8501120' }
  ];
  var PER_DIR = 3;
  var URL = 'https://transport.opendata.ch/v1/stationboard?id=8501031&limit=30' +
    '&fields[]=stationboard/to&fields[]=stationboard/category&fields[]=stationboard/number' +
    '&fields[]=stationboard/stop/departureTimestamp&fields[]=stationboard/stop/delay' +
    '&fields[]=stationboard/stop/platform&fields[]=stationboard/stop/prognosis/platform' +
    '&fields[]=stationboard/passList/station/id';
  var IDLE_MS = 45 * 1000;
  var AHEAD_MS = 24 * 3600 * 1000;
  var rows = {};
  var desk = [];
  var more = [];
  var off = 0;
  var touched = 0;
  var busy = false;
  var ended = false;
  var rail;

  function row(parent) {
    var r = document.createElement('div');
    r.className = 'dep';
    parent.appendChild(r);
    return {
      t: DC.el('span', 'dt', r), ln: DC.el('span', 'dl', r), rm: DC.el('span', 'dr', r),
      pl: DC.el('span', 'dp', r), to: DC.el('span', 'dd', r)
    };
  }

  function build() {
    var i, j;
    for (i = 0; i < DIRS.length; i++) {
      rows[DIRS[i].key] = [];
      for (j = 0; j < PER_DIR; j++) { rows[DIRS[i].key].push(row(DC.$('rail-' + DIRS[i].key))); }
    }
    for (j = 0; j < PER_DIR; j++) { desk.push(row(DC.$('cff-rows'))); }
  }

  /* One departure: time, line and delay, destination, platform (red when changed), time left. */
  function fill(r, x, now) {
    var mins = Math.max(0, Math.round((x.t + x.delay * 60000 - now) / 60000));
    var changed = x.npl && x.npl !== x.pl;
    DC.text(r.t, DC.hm(x.t));
    DC.text(r.ln, x.line + (x.delay ? ' +' + x.delay + '\u2032' : ''));
    r.ln.className = x.delay ? 'dl late' : 'dl';
    DC.text(r.to, x.to.toUpperCase());
    DC.text(r.pl, (changed ? x.npl : x.pl) ? 'QUAI ' + (changed ? x.npl : x.pl) : 'QUAI ?');
    r.pl.className = changed ? 'dp late' : 'dp';
    DC.text(r.rm, mins === 0 ? 'NOW' : (mins < 100 ? mins + ' MIN' : Math.floor(mins / 60) + 'H' + DC.pad(mins % 60)));
  }

  function blank(r, msg) {
    DC.text(r.t, '\u2013');
    DC.text(r.ln, '');
    r.ln.className = 'dl';
    DC.text(r.to, msg);
    DC.text(r.pl, '');
    r.pl.className = 'dp';
    DC.text(r.rm, '');
  }

  function parse(j) {
    var out = [];
    var i, k, d, x, ids, dir, stop;
    for (i = 0; i < j.stationboard.length; i++) {
      x = j.stationboard[i];
      stop = x.stop || {};
      if (!DC.num(stop.departureTimestamp)) { continue; }
      ids = '';
      for (k = 1; x.passList && k < x.passList.length; k++) {
        if (x.passList[k].station && x.passList[k].station.id) { ids += x.passList[k].station.id + ','; }
      }
      dir = '';
      for (d = 0; d < DIRS.length; d++) {
        if (ids.indexOf(DIRS[d].id) > -1) { dir = DIRS[d].key; }
      }
      if (!dir) { continue; }
      out.push({
        dir: dir,
        t: stop.departureTimestamp * 1000,
        delay: typeof stop.delay === 'number' && stop.delay > 0 ? stop.delay : 0,
        line: (x.category || '') + (x.number || ''),
        to: String(x.to || ''),
        pl: String(stop.platform || ''),
        npl: stop.prognosis && stop.prognosis.platform ? String(stop.prognosis.platform) : ''
      });
    }
    return out;
  }

  /* Live board followed by the later pages loaded on demand, without the runs both contain. */
  function merged() {
    var d = rail.state.data;
    var out = d ? d.list.slice(0) : [];
    var seen = {};
    var i, k;
    for (i = 0; i < out.length; i++) { seen[out[i].t + out[i].line + out[i].to] = 1; }
    for (i = 0; i < more.length; i++) {
      k = more[i].t + more[i].line + more[i].to;
      if (!seen[k]) {
        seen[k] = 1;
        out.push(more[i]);
      }
    }
    out.sort(function (a, b) { return a.t - b.t; });
    return out;
  }

  /* Trains still to leave, per direction. */
  function counts(list, now) {
    var c = {};
    var i;
    for (i = 0; i < DIRS.length; i++) { c[DIRS[i].key] = 0; }
    for (i = 0; i < list.length; i++) {
      if (list[i].t + list[i].delay * 60000 >= now - 30000) { c[list[i].dir]++; }
    }
    return c;
  }

  function least(c) {
    var m = c[DIRS[0].key];
    var i;
    for (i = 1; i < DIRS.length; i++) { m = Math.min(m, c[DIRS[i].key]); }
    return m;
  }
  function most(c) {
    var m = 0;
    var i;
    for (i = 0; i < DIRS.length; i++) { m = Math.max(m, c[DIRS[i].key]); }
    return m;
  }

  /* Loads the board after the last known train when fewer than two pages are left in a direction. */
  function extend() {
    var list = merged();
    var now = DC.now();
    var last, d;
    if (busy || ended || !list.length || least(counts(list, now)) >= off + 3 * PER_DIR) { return; }
    last = list[list.length - 1].t;
    if (last > now + AHEAD_MS) {
      ended = true;
      return;
    }
    d = new Date(last);
    busy = true;
    DC.getJSON(URL + '&datetime=' + d.getFullYear() + '-' + DC.pad(d.getMonth() + 1) + '-' + DC.pad(d.getDate()) +
      '%20' + DC.pad(d.getHours()) + ':' + DC.pad(d.getMinutes()), function (j) {
      var got = null;
      var before = merged().length;
      try { got = parse(j); } catch (e) { got = null; }
      busy = false;
      if (got) {
        more = more.concat(got);
        if (merged().length === before) { ended = true; }
      }
      DC.renderAll();
      if (got && off) { extend(); }
    }, function () {
      busy = false;
      DC.renderAll();
    });
  }

  function go(step) {
    var max;
    if (step === 0) {
      off = 0;
      more = [];
      ended = false;
    } else {
      max = most(counts(merged(), DC.now())) - 1;
      off = Math.max(0, Math.min(off + step * PER_DIR, max - max % PER_DIR));
    }
    touched = DC.now();
    if (off) { extend(); }
    DC.renderAll();
  }

  function bind(id, step) {
    DC.tap(DC.$(id), function () {
      if (DC.$(id).className.indexOf('off') < 0) { go(step); }
    });
  }

  rail = DC.register({
    key: 'rail',
    every: 60 * 1000,
    staleMs: 5 * 60 * 1000,
    pull: function () {
      if (!DC.begin(rail)) { return; }
      DC.getJSON(URL, function (j) {
        var list = null;
        try { list = parse(j); } catch (e) { list = null; }
        if (!list) {
          DC.failed(rail);
          return;
        }
        DC.succeed(rail, { list: list, t: DC.now() }, 'OPENDATA.CH');
      }, function () {
        DC.failed(rail);
      });
    },
    render: function () {
      var d = rail.state.data;
      var now = DC.now();
      var list, i, j, n, skip, x, st;
      if (off && now - touched > IDLE_MS) {
        off = 0;
        more = [];
        ended = false;
      }
      list = merged();
      DC.setStatus(DC.$('rail-st'), rail);
      DC.text(DC.$('rail-pg'), off ? 'TRAINS ' + (off + 1) + '\u2013' + (off + PER_DIR) : '');
      DC.$('rail-now').style.display = DC.$('rail-early').style.display = off ? 'block' : 'none';
      DC.$('rail-later').className = most(counts(list, now)) > off + PER_DIR ? 'nb' : 'nb off';
      for (i = 0; i < DIRS.length; i++) {
        n = 0;
        skip = off;
        for (j = 0; j < list.length && n < PER_DIR; j++) {
          x = list[j];
          if (x.dir !== DIRS[i].key || x.t + x.delay * 60000 < now - 30000) { continue; }
          if (skip > 0) {
            skip--;
            continue;
          }
          fill(rows[x.dir][n++], x, now);
        }
        for (; n < PER_DIR; n++) { blank(rows[DIRS[i].key][n], d ? (off && busy ? 'LOADING' : 'NO DEPARTURE LISTED') : ''); }
      }
      st = DC.setStatus(DC.$('cff-st'), rail);
      DC.text(DC.$('cff-live'), st.cls === 'live' ? ' \u00b7 LIVE' : '');
      n = 0;
      for (j = 0; j < list.length && n < PER_DIR; j++) {
        if (list[j].t + list[j].delay * 60000 >= now - 30000) { fill(desk[n++], list[j], now); }
      }
      for (; n < PER_DIR; n++) { blank(desk[n], d ? 'NO DEPARTURE LISTED' : ''); }
    }
  });

  build();
  bind('rail-later', 1);
  bind('rail-early', -1);
  bind('rail-now', 0);
}());
