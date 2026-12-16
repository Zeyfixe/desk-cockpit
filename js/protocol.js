/* DESK status card: PIERCE & PIERCE operational protocol. Static status, one focus line shown at a time, changed every 20 s. No network. */
(function () {
  'use strict';

  var EVERY_MS = 20 * 1000;
  var LINES = [
    'DISCIPLINE BEFORE MOOD.',
    'ONE TASK. FULL ATTENTION.',
    'CUT WHAT DOES NOT SERVE.',
    'PRECISION IS A HABIT.',
    'CALM. EXACT. ON TIME.',
    'NO NOISE. ONLY SIGNAL.'
  ];

  function render() {
    var i = Math.floor(DC.now() / EVERY_MS) % LINES.length;
    DC.text(DC.$('pp-line'), LINES[i]);
    DC.text(DC.$('pp-n'), DC.pad(i + 1) + ' / ' + DC.pad(LINES.length));
  }

  render();
  window.setInterval(render, 1000);
}());
