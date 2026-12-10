/* Next appointments, read off data/schedule.json (edited in the repo; no calendar account is connected). */
(function () {
  'use strict';

  var ROWS = 3;
  var rows = [];
  var sched;

  /* "2026-12-14T09:30" as local time; old Safari reads zone-less ISO strings as UTC, so parse by hand. */
  function parseLocal(s) {
    var m = /^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d))?/.exec(String(s));
    if (!m) { return 0; }
    return new Date(+m[1], +m[2] - 1, +m[3], m[4] ? +m[4] : 0, m[5] ? +m[5] : 0).getTime();
  }

  function until(t) {
    var m = Math.round((t - DC.now()) / 60000);
    if (m <= 0) { return 'NOW'; }
    if (m < 60) { return 'IN ' + m + ' MIN'; }
    if (m < 48 * 60) { return 'IN ' + Math.floor(m / 60) + ' H'; }
    return 'IN ' + Math.floor(m / 1440) + ' D';
  }

  function build() {
    var i, r, top;
    for (i = 0; i < ROWS; i++) {
      r = document.createElement('div');
      r.className = 'ap';
      DC.$('sched-list').appendChild(r);
      top = document.createElement('div');
      top.className = 'ap1';
      r.appendChild(top);
      rows.push({ rm: DC.el('span', 'ar', top), when: DC.el('span', 'aw', top), title: DC.el('div', 'at', r) });
    }
  }

  sched = DC.register({
    key: 'sched',
    every: 10 * 60 * 1000,
    staleMs: 3650 * 24 * 3600 * 1000,
    pull: function () {
      if (!DC.begin(sched)) { return; }
      DC.getJSON('data/schedule.json?t=' + DC.now(), function (j) {
        var list = [];
        var i, it, t;
        if (!j.items || typeof j.items.length !== 'number') {
          DC.failed(sched);
          return;
        }
        for (i = 0; i < j.items.length; i++) {
          it = j.items[i] || {};
          t = parseLocal(it.start);
          if (t && it.title) {
            list.push({
              t: t, end: parseLocal(it.end) || t + (String(it.start).length <= 10 ? 86400000 : 3600000),
              allDay: String(it.start).length <= 10, title: String(it.title), where: String(it.location || '')
            });
          }
        }
        list.sort(function (a, b) { return a.t - b.t; });
        DC.succeed(sched, { list: list, t: DC.now() }, 'REPO FILE');
      }, function () {
        DC.failed(sched);
      });
    },
    render: function () {
      var d = sched.state.data;
      var now = DC.now();
      var n = 0;
      var i, x, r;
      DC.setStatus(DC.$('sched-st'), sched);
      for (i = 0; d && i < d.list.length && n < ROWS; i++) {
        x = d.list[i];
        if (x.end < now) { continue; }
        r = rows[n++];
        DC.text(r.when, DC.dayLabel(x.t) + (x.allDay ? '' : ' \u00b7 ' + DC.hm(x.t)));
        DC.text(r.rm, until(x.t));
        DC.text(r.title, x.title.toUpperCase() + (x.where ? ' \u00b7 ' + x.where.toUpperCase() : ''));
      }
      if (n === 0) {
        DC.text(rows[0].when, d ? 'NO UPCOMING ITEMS' : (sched.state.failed ? 'SCHEDULE FILE UNAVAILABLE' : ''));
        DC.text(rows[0].rm, '');
        DC.text(rows[0].title, d ? 'ADD ITEMS IN DATA/SCHEDULE.JSON' : '');
        n = 1;
      }
      for (; n < ROWS; n++) {
        DC.text(rows[n].when, '');
        DC.text(rows[n].rm, '');
        DC.text(rows[n].title, '');
      }
    }
  });

  build();
}());
