// What a notch or a rounded corner takes from each side of the game, in its own pixels. side: 0 left, 1 top, 2 right, 3 bottom.
mergeInto(LibraryManager.library, {
  EbbInset: function (side) {
    try {
      var probe = document.getElementById("ebb-inset"); if (!probe) { probe = document.createElement("div"); probe.id = "ebb-inset"; probe.style.cssText = "position:fixed;visibility:hidden;pointer-events:none;width:0;height:0;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)"; document.body.appendChild(probe); }
      var c = Module.canvas, s = getComputedStyle(probe), r = c.getBoundingClientRect(), v = parseFloat([s.paddingLeft, s.paddingTop, s.paddingRight, s.paddingBottom][side]) || 0;
      v = Math.max(0, v - [r.left, r.top, innerWidth - r.right, innerHeight - r.bottom][side]);      // the page may already keep the picture clear of it
      return v * (side % 2 ? c.height / Math.max(1, c.clientHeight) : c.width / Math.max(1, c.clientWidth));
    } catch (e) { return 0; }
  }
});
