/* Eneba TRY to CHF margin: cost = TRY price x (1 - discount) / rate x 1.05 (5% fee); margin = CHF reference - cost. */
(function () {
  'use strict';

  var FEE = 0.05;
  var FIELDS = ['en-try', 'en-disc', 'en-ref'];

  function val(id) {
    var v = parseFloat(String(DC.$(id).value).replace(',', '.'));
    return isFinite(v) && v >= 0 ? v : NaN;
  }

  function out(cost, margin, note, down) {
    DC.text(DC.$('en-cost'), cost);
    DC.text(DC.$('en-margin'), margin);
    DC.$('en-margin').className = down ? 'big dn' : 'big';
    DC.text(DC.$('en-pct'), note);
  }

  function render() {
    var fx = DC.fx.state.data;
    var price = val('en-try');
    var disc = val('en-disc');
    var ref = val('en-ref');
    var st = DC.setStatus(DC.$('en-st'), DC.fx);
    var cost, margin;
    if (isNaN(disc)) { disc = 0; }
    DC.text(DC.$('en-rate'), fx ? fx.try_.toFixed(2) : '\u2013');
    if (!fx) { return out('\u2013', '\u2013', 'NO RATE AVAILABLE', false); }
    if (isNaN(price)) { return out('\u2013', '\u2013', 'ENTER A TRY PRICE', false); }
    if (disc > 100) { return out('\u2013', '\u2013', 'DISCOUNT ABOVE 100%', false); }
    cost = price * (1 - disc / 100) / fx.try_ * (1 + FEE);
    if (isNaN(ref) || ref === 0) { return out(DC.fmt(cost, 2), '\u2013', 'ENTER A CHF REFERENCE PRICE', false); }
    margin = ref - cost;
    return out(DC.fmt(cost, 2), (margin >= 0 ? '+' : '') + DC.fmt(margin, 2),
      DC.fmt(margin / ref * 100, 1) + '% OF CHF PRICE' + (st.cls === 'live' ? '' : ' \u00b7 RATE NOT LIVE'), margin < 0);
  }

  function changed() {
    var o = {};
    var i;
    for (i = 0; i < FIELDS.length; i++) { o[FIELDS[i]] = DC.$(FIELDS[i]).value; }
    DC.store('dc.eneba', o);
    render();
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
    DC.onRate = render;
  }());
}());
