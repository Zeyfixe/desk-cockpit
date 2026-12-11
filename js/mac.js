/* Mac hardware monitor: CPU, RAM, battery and power source polled off a small HTTP server on the Mac.
   Payload: {"cpu":12.5,"ram":45.2,"battery":90,"plugged":true}.
   Kept apart from the DC module list so that a Mac that is asleep or away never marks the other sources as down.
   Polls only while the MAC view is on screen. Nothing is cached: old hardware readings are worthless. */
(function () {
  'use strict';

  var HOST = '192.168.1.186:8080';
  var URL = 'http://' + HOST + '/';
  var EVERY_MS = 2500;
  var TIMEOUT_MS = 2000;
  var MISSES_BEFORE_OFFLINE = 2;
  /* An https page may not read an http address: Safari drops the request before it leaves the phone. */
  var BLOCKED = window.location.protocol === 'https:';

  var data = null;
  var lastOk = 0;
  var misses = 0;
  var tried = false;
  var busy = false;

  function pct(v) { return typeof v === 'number' && isFinite(v) && v >= 0 && v <= 100; }
  function hms(t) {
    var d = new Date(t);
    return DC.hm(t) + ':' + DC.pad(d.getSeconds());
  }

  function gauge(id, v, dec) {
    DC.text(DC.$(id), v === null ? '--' : v.toFixed(dec) + '%');
    DC.$(id + '-bar').style.width = (v === null ? 0 : Math.round(v)) + '%';
  }

  function render() {
    var st = DC.$('mac-st');
    var d = data;
    var cls, txt;
    gauge('mac-cpu', d ? d.cpu : null, 1);
    gauge('mac-ram', d ? d.ram : null, 1);
    gauge('mac-bat', d && d.battery !== null ? d.battery : null, 0);
    DC.text(DC.$('mac-pow'), d && d.plugged !== null ? (d.plugged ? 'PLUGGED IN' : 'ON BATTERY') : '--');
    if (d) {
      cls = misses ? 'stale' : 'live';
      txt = (misses ? 'NO REPLY \u00b7 RETRYING \u00b7 LAST OK ' : 'LIVE \u00b7 ') + hms(lastOk);
    } else if (!tried) {
      cls = '';
      txt = 'CONNECTING';
    } else {
      cls = 'fail';
      txt = 'OFFLINE' + (BLOCKED ? ' \u00b7 HTTPS PAGE CANNOT READ HTTP' : (lastOk ? ' \u00b7 LAST OK ' + hms(lastOk) : ' \u00b7 NO REPLY'));
    }
    st.className = 'st' + (cls ? ' ' + cls : '');
    DC.text(st.lastChild, txt);
  }

  function miss() {
    busy = false;
    tried = true;
    misses++;
    if (misses >= MISSES_BEFORE_OFFLINE) { data = null; }
    render();
  }

  function poll() {
    if (busy || document.hidden || DC.$('v-mac').style.display === 'none') { return; }
    busy = true;
    DC.getJSON(URL, function (j) {
      if (!pct(j.cpu) || !pct(j.ram)) {
        miss();
        return;
      }
      busy = false;
      tried = true;
      misses = 0;
      lastOk = DC.now();
      data = {
        cpu: j.cpu, ram: j.ram,
        battery: pct(j.battery) ? j.battery : null,
        plugged: typeof j.plugged === 'boolean' ? j.plugged : null
      };
      render();
    }, miss, TIMEOUT_MS);
  }

  function safePoll() {
    try { poll(); } catch (e) { busy = false; }
  }

  DC.text(DC.$('mac-host'), HOST);
  render();
  DC.tap(DC.$('tab-mac'), function () { window.setTimeout(safePoll, 0); });
  window.setInterval(safePoll, EVERY_MS);
  window.setTimeout(safePoll, 0);
}());
