/* SBB/CFF station clock: the second hand sweeps the dial in 58.5 s, waits at 12, then the minute hand jumps. */
(function () {
  'use strict';
  var lastMinute = -1;
  var raf = window.requestAnimationFrame || window.webkitRequestAnimationFrame;

  function buildTicks() {
    var g = DC.$('ticks');
    var i, r, big;
    for (i = 0; i < 60; i++) {
      big = i % 5 === 0;
      r = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
      r.setAttribute('x', big ? '96.6' : '99.2');
      r.setAttribute('y', '6');
      r.setAttribute('width', big ? '6.8' : '1.6');
      r.setAttribute('height', big ? '23' : '7');
      r.setAttribute('fill', '#000');
      r.setAttribute('transform', 'rotate(' + (i * 6) + ' 100 100)');
      g.appendChild(r);
    }
  }

  function rot(id, deg) {
    DC.$(id).setAttribute('transform', 'rotate(' + deg.toFixed(2) + ' 100 100)');
  }

  function tick() {
    var d = new Date();
    var m = d.getMinutes();
    var h = d.getHours();
    rot('sh', Math.min((d.getSeconds() * 1000 + d.getMilliseconds()) / 58500, 1) * 360);
    if (m !== lastMinute) {
      lastMinute = m;
      rot('mh', m * 6);
      rot('hh', (h % 12) * 30 + m * 0.5);
      DC.text(DC.$('digital'), DC.pad(h) + ':' + DC.pad(m));
      DC.text(DC.$('date'), DC.dayLabel(d.getTime()) + ' ' + d.getFullYear());
    }
  }

  function loop() {
    tick();
    raf(loop);
  }

  buildTicks();
  tick();
  if (raf) { raf(loop); } else { window.setInterval(tick, 100); }
}());
