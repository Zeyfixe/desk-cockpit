/* Markets: USD/CHF and EUR/CHF through a chain of FX sources. */
(function () {
  'use strict';

  /* Each source maps its payload to { usd, eur (units per 1 CHF), t (ms, time of the rate) }. */
  var FX_SOURCES = [
    {
      name: 'FRANKFURTER',
      url: 'https://api.frankfurter.dev/v1/latest?base=CHF&symbols=USD,EUR',
      parse: function (j) {
        return { usd: j.rates.USD, eur: j.rates.EUR, t: Date.parse(j.date + 'T15:00:00Z') };
      }
    },
    {
      name: 'OPEN.ER-API',
      url: 'https://open.er-api.com/v6/latest/CHF',
      parse: function (j) {
        return { usd: j.rates.USD, eur: j.rates.EUR, t: j.time_last_update_unix * 1000 };
      }
    },
    {
      name: 'CURRENCY-API',
      url: 'https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/chf.min.json',
      parse: function (j) {
        return { usd: j.chf.usd, eur: j.chf.eur, t: Date.parse(j.date + 'T00:00:00Z') };
      }
    }
  ];
  var fx;

  function setTile(id, val, sub, subDown, m) {
    var node = DC.$(id);
    var kids = node.children;
    var st = DC.setStatus(kids[3], m);
    DC.text(kids[1], val);
    DC.text(kids[2], sub);
    kids[2].className = subDown ? 'sub dn' : 'sub';
    node.className = node.className.replace(/ (live|stale|fail)/g, '') + (st.cls ? ' ' + st.cls : '');
  }

  function tryFx(i) {
    var s;
    if (i >= FX_SOURCES.length) {
      DC.failed(fx);
      return;
    }
    s = FX_SOURCES[i];
    DC.getJSON(s.url, function (j) {
      var d = null;
      try { d = s.parse(j); } catch (e) { d = null; }
      if (!d || !DC.num(d.usd) || !DC.num(d.eur) || !DC.num(d.t)) {
        tryFx(i + 1);
        return;
      }
      DC.succeed(fx, d, s.name);
    }, function () {
      tryFx(i + 1);
    });
  }

  fx = DC.register({
    key: 'fx',
    every: 15 * 60 * 1000,
    staleMs: 4 * 24 * 3600 * 1000,
    pull: function () {
      if (DC.begin(fx)) { tryFx(0); }
    },
    render: function () {
      var d = fx.state.data;
      setTile('t-usd', d ? (1 / d.usd).toFixed(4) : '\u2013', d ? '1 CHF = ' + d.usd.toFixed(4) + ' USD' : '', false, fx);
      setTile('t-eur', d ? (1 / d.eur).toFixed(4) : '\u2013', d ? '1 CHF = ' + d.eur.toFixed(4) + ' EUR' : '', false, fx);
    }
  });
}());
