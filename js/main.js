/* Tabs and start-up. */
(function () {
  'use strict';

  var TABS = ['desk', 'gland', 'eneba', 'mac'];

  function show(name) {
    var i;
    for (i = 0; i < TABS.length; i++) {
      DC.$('v-' + TABS[i]).style.display = TABS[i] === name ? 'block' : 'none';
      DC.$('tab-' + TABS[i]).className = TABS[i] === name ? 'tab cur' : 'tab';
    }
    if (name !== 'eneba' && document.activeElement && document.activeElement.blur) { document.activeElement.blur(); }
    window.scrollTo(0, 0);
    DC.store('dc.tab', name);
  }

  function bind(name) {
    DC.tap(DC.$('tab-' + name), function () { show(name); });
  }

  (function init() {
    var last = DC.load('dc.tab');
    var i;
    for (i = 0; i < TABS.length; i++) { bind(TABS[i]); }
    DC.tap(DC.$('tab-refresh'), DC.refresh);
    show(last === 'gland' || last === 'eneba' || last === 'mac' ? last : 'desk');
    DC.start();
  }());
}());
