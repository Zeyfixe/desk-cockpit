/* Weather for Gland (open-meteo.com): temperature, high/low, rain probability over the next 3 hours. */
(function () {
  'use strict';

  var URL = 'https://api.open-meteo.com/v1/forecast?latitude=46.4208&longitude=6.2701' +
    '&current=temperature_2m,weather_code&hourly=precipitation_probability' +
    '&daily=temperature_2m_max,temperature_2m_min&timezone=Europe%2FZurich&forecast_days=2&timeformat=unixtime';
  var ICONS = ['clear', 'cloud', 'fog', 'rain', 'snow'];
  var wx;

  /* WMO weather code to [icon, label]. */
  function describe(c) {
    if (c === 0) { return ['clear', 'CLEAR']; }
    if (c === 1) { return ['clear', 'MOSTLY CLEAR']; }
    if (c === 2) { return ['cloud', 'PARTLY CLOUDY']; }
    if (c === 3) { return ['cloud', 'OVERCAST']; }
    if (c === 45 || c === 48) { return ['fog', 'FOG']; }
    if (c >= 51 && c <= 57) { return ['rain', 'DRIZZLE']; }
    if (c >= 61 && c <= 67) { return ['rain', 'RAIN']; }
    if (c >= 71 && c <= 77) { return ['snow', 'SNOW']; }
    if (c >= 80 && c <= 82) { return ['rain', 'SHOWERS']; }
    if (c === 85 || c === 86) { return ['snow', 'SNOW SHOWERS']; }
    if (c >= 95) { return ['rain', 'THUNDERSTORM']; }
    return ['cloud', 'CODE ' + c];
  }

  function isNum(v) { return typeof v === 'number' && isFinite(v); }
  function deg(v, dec) { return (v <= -0.5 ? '\u2212' : '') + Math.abs(v).toFixed(dec) + '\u00b0'; }

  wx = DC.register({
    key: 'wx',
    every: 15 * 60 * 1000,
    staleMs: 2 * 3600 * 1000,
    pull: function () {
      if (!DC.begin(wx)) { return; }
      DC.getJSON(URL, function (j) {
        var d = null;
        try {
          d = {
            temp: j.current.temperature_2m, code: j.current.weather_code, t: j.current.time * 1000,
            hi: j.daily.temperature_2m_max[0], lo: j.daily.temperature_2m_min[0],
            ht: j.hourly.time, hp: j.hourly.precipitation_probability
          };
          if (!isNum(d.temp) || !isNum(d.hi) || !isNum(d.lo) || !DC.num(d.t) || !d.ht.length) { d = null; }
        } catch (e) { d = null; }
        if (!d) {
          DC.failed(wx);
          return;
        }
        DC.succeed(wx, d, 'OPEN-METEO');
      }, function () {
        DC.failed(wx);
      });
    },
    render: function () {
      var d = wx.state.data;
      var now = DC.now();
      var rain = -1;
      var n = 0;
      var i, info;
      DC.setStatus(DC.$('wx-st'), wx);
      for (i = 0; d && i < d.ht.length && n < 3; i++) {
        if (d.ht[i] * 1000 + 3600000 > now) {
          n++;
          if (isNum(d.hp[i]) && d.hp[i] > rain) { rain = d.hp[i]; }
        }
      }
      info = d ? describe(d.code) : ['', ''];
      for (i = 0; i < ICONS.length; i++) {
        DC.$('wi-' + ICONS[i]).setAttribute('display', ICONS[i] === info[0] ? 'inline' : 'none');
      }
      DC.text(DC.$('wx-temp'), d ? deg(d.temp, 1) : '\u2013');
      DC.text(DC.$('wx-label'), info[1]);
      DC.text(DC.$('wx-hilo'), d ? 'HIGH ' + deg(d.hi, 0) + ' \u00b7 LOW ' + deg(d.lo, 0) : '');
      DC.text(DC.$('wx-rain'), d ? 'RAIN NEXT 3H \u00b7 ' + (rain < 0 || n < 3 ? 'N/A' : rain + '%') : '');
    }
  });
}());
