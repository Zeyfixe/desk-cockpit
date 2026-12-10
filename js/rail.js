/* Departures at Gland station (transport.opendata.ch): next trains calling at Geneve and at Lausanne. */
(function () {
  'use strict';

  var DIRS = [
    { key: 'ge', id: '8501008' },
    { key: 'ls', id: '8501120' }
  ];
  var PER_DIR = 2;
  var URL = 'https://transport.opendata.ch/v1/stationboard?id=8501031&limit=30' +
    '&fields[]=stationboard/to&fields[]=stationboard/category&fields[]=stationboard/number' +
    '&fields[]=stationboard/stop/departureTimestamp&fields[]=stationboard/stop/delay' +
    '&fields[]=stationboard/stop/platform&fields[]=stationboard/stop/prognosis/platform' +
    '&fields[]=stationboard/passList/station/id';
  var rows = {};
  var rail;

  function build() {
    var i, j, r;
    for (i = 0; i < DIRS.length; i++) {
      rows[DIRS[i].key] = [];
      for (j = 0; j < PER_DIR; j++) {
        r = document.createElement('div');
        r.className = 'dep';
        DC.$('rail-' + DIRS[i].key).appendChild(r);
        rows[DIRS[i].key].push({
          t: DC.el('span', 'dt', r), ln: DC.el('span', 'dl', r), rm: DC.el('span', 'dr', r),
          pl: DC.el('span', 'dp', r), to: DC.el('span', 'dd', r)
        });
      }
    }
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
      var i, j, n, x, r, real, mins, changed;
      DC.setStatus(DC.$('rail-st'), rail);
      for (i = 0; i < DIRS.length; i++) {
        n = 0;
        for (j = 0; d && j < d.list.length && n < PER_DIR; j++) {
          x = d.list[j];
          real = x.t + x.delay * 60000;
          if (x.dir !== DIRS[i].key || real < now - 30000) { continue; }
          r = rows[x.dir][n++];
          mins = Math.max(0, Math.round((real - now) / 60000));
          changed = x.npl && x.npl !== x.pl;
          DC.text(r.t, DC.hm(x.t));
          DC.text(r.ln, x.line + (x.delay ? ' +' + x.delay + '\u2032' : ''));
          r.ln.className = x.delay ? 'dl late' : 'dl';
          DC.text(r.to, x.to.toUpperCase());
          DC.text(r.pl, (changed ? x.npl : x.pl) ? 'QUAI ' + (changed ? x.npl : x.pl) : 'QUAI ?');
          r.pl.className = changed ? 'dp late' : 'dp';
          DC.text(r.rm, mins === 0 ? 'NOW' : (mins < 100 ? mins + ' MIN' : Math.floor(mins / 60) + 'H' + DC.pad(mins % 60)));
        }
        for (; n < PER_DIR; n++) {
          r = rows[DIRS[i].key][n];
          DC.text(r.t, '\u2013');
          DC.text(r.ln, '');
          r.ln.className = 'dl';
          DC.text(r.to, d ? 'NO DEPARTURE LISTED' : '');
          DC.text(r.pl, '');
          DC.text(r.rm, '');
        }
      }
    }
  });

  build();
}());
