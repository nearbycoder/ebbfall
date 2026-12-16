// The browser owns the motors: controllers through the Gamepad API, phones through navigator.vibrate. Silent where neither exists.
mergeInto(LibraryManager.library, {
  EbbRumble: function (low, high, ms, phone) {
    try {
      if (phone) { if (navigator.vibrate && low + high > 0.3) navigator.vibrate(Math.min(60, Math.round(ms * 0.35))); return; }
      var pads = navigator.getGamepads ? navigator.getGamepads() : [];
      for (var i = 0; i < pads.length; i++) {
        var m = pads[i] && pads[i].vibrationActuator; if (!m || !m.playEffect) continue;
        var p = m.playEffect("dual-rumble", { startDelay: 0, duration: ms, strongMagnitude: Math.min(1, low), weakMagnitude: Math.min(1, high) }); if (p && p.catch) p.catch(function () {});
      }
    } catch (e) {}
  }
});
