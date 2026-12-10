/* Eneba TRY to CHF arbitrage.
   cost      = TRY amount x (1 - Eneba discount) / (CHF/TRY rate) x 1.05   (5% fee)
   net saved = Swiss Apple Store price (typed in by the user, never looked up) - cost
   net disc. = net saved / Swiss Apple Store price, rounded to 0.1%
   Badge: above 10% profitable, below 10% not, exactly 10.0% shown as the limit. */
(function () {
  'use strict';

  var FEE = 0.05;
  var LIMIT = 10;
  var FIELDS = ['en-try', 'en-disc', 'en-ref'];
  var PRESETS = [250, 500, 1000];

  function val(id) {
    var v = parseFloat(String(DC.$(id).value).replace(',', '.'));
    return isFinite(v) && v >= 0 ? v : NaN;
  }

  function badge(cls, txt) {
    var b = DC.$('en-badge');
    b.className = cls ? 'badge ' + cls : 'badge';
    DC.text(b, txt);
  }

  function out(cost, saved, note, down) {
    DC.text(DC.$('en-cost'), cost);
    DC.text(DC.$('en-margin'), saved);
    DC.$('en-margin').className = down ? 'big dn' : 'big';
    DC.text(DC.$('en-pct'), note);
  }

  function renderPresets(price) {
    var i;
    for (i = 0; i < PRESETS.length; i++) {
      DC.$('en-p' + PRESETS[i]).className = price === PRESETS[i] ? 'pre cur' : 'pre';
    }
  }

  function renderRate() {
    var s = DC.fx.state;
    var st = DC.setStatus(DC.$('en-st'), DC.fx);
    DC.text(DC.$('en-rate'), s.data ? s.data.try_.toFixed(2) : '\u2013');
    if (s.busy) {
      DC.text(DC.$('en-st').lastChild, 'REFRESHING\u2026');
    } else if (s.data) {
      DC.text(DC.$('en-st').lastChild, st.txt + ' \u00b7 RATE OF ' + DC.stamp(s.data.t));
    }
    return st;
  }

  function render() {
    var fx = DC.fx.state.data;
    var price = val('en-try');
    var disc = val('en-disc');
    var ref = val('en-ref');
    var st = renderRate();
    var cost, saved, pct, tail;
    renderPresets(price);
    if (isNaN(disc)) { disc = 0; }
    badge('', '\u2013');
    if (!fx) { return out('\u2013', '\u2013', 'NO RATE AVAILABLE', false); }
    if (isNaN(price)) { return out('\u2013', '\u2013', 'PICK OR ENTER A TRY AMOUNT', false); }
    if (disc > 100) { return out('\u2013', '\u2013', 'DISCOUNT ABOVE 100%', false); }
    cost = price * (1 - disc / 100) / fx.try_ * (1 + FEE);
    if (isNaN(ref) || ref === 0) { return out(DC.fmt(cost, 2), '\u2013', 'ENTER THE APPLE CH PRICE', false); }
    saved = ref - cost;
    pct = Math.round(saved / ref * 1000) / 10;
    tail = st.cls === 'live' ? '' : ' \u00b7 RATE NOT LIVE';
    if (pct > LIMIT) {
      badge('good', 'PROFITABLE');
    } else if (pct < LIMIT) {
      badge('bad', 'BELOW 10%');
    } else {
      badge('edge', 'AT 10% LIMIT');
    }
    return out(DC.fmt(cost, 2), (saved >= 0 ? '+' : '') + DC.fmt(saved, 2),
      'NET DISCOUNT ' + DC.fmt(pct, 1) + '%' + (pct === LIMIT ? ' \u00b7 NOT ABOVE 10%' : '') + tail, saved < 0);
  }

  function changed() {
    var o = {};
    var i;
    for (i = 0; i < FIELDS.length; i++) { o[FIELDS[i]] = DC.$(FIELDS[i]).value; }
    DC.store('dc.eneba', o);
    render();
  }

  function preset(n) {
    DC.tap(DC.$('en-p' + n), function () {
      DC.$('en-try').value = String(n);
      changed();
    });
  }

  (function init() {
    var saved = DC.load('dc.eneba') || {};
    var i, f;
    for (i = 0; i < FIELDS.length; i++) {
      f = DC.$(FIELDS[i]);
      if (typeof saved[FIELDS[i]] === 'string') { f.value = saved[FIELDS[i]]; }
      f.addEventListener('input', changed, false);
      f.addEventListener('change', changed, false);
    }
    for (i = 0; i < PRESETS.length; i++) { preset(PRESETS[i]); }
    DC.tap(DC.$('en-raterow'), function () {
      DC.fx.pull();
      DC.renderAll();
    });
    DC.onRate = render;
  }());
}());
