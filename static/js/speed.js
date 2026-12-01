/* CyberMap AI - speed card: ping/jitter chips, 50 Mbps-grid gauge that
   rescales, button disabled while testing, first test auto-runs 12 s after
   load (F-05). */
(function () {
  "use strict";

  var gauge, ctx;
  var current = { online: null, ping_ms: null, jitter_ms: null, download_mbps: null, testing: false };
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function t(key) { return window.CYBERMAP_I18N.t(key); }

  function chip(id, value, unit, offline) {
    var el = document.getElementById(id);
    if (!el) { return; }
    el.textContent = offline ? t("speed.offline") : (value === null || value === undefined ? "--" : value + " " + unit);
    el.classList.toggle("off", !!offline);
  }

  function render() {
    var off = current.online === false;
    chip("spPing", current.ping_ms, "ms", off);
    chip("spJitter", current.jitter_ms, "ms", off);
    chip("spDown", current.download_mbps, "Mbps", off && current.download_mbps === null);
    drawGauge();
    var btn = document.getElementById("speedBtn");
    if (btn) {
      btn.disabled = !!current.testing;
      btn.textContent = current.testing ? t("speed.testing") : t("speed.run");
    }
  }

  // Gauge rescales: grid step 50 Mbps, max = ceil(max(value,50)/50)*50
  function drawGauge() {
    if (!ctx) { return; }
    var dpr = window.devicePixelRatio || 1;
    var rect = gauge.getBoundingClientRect();
    var w = rect.width || 220, h = 130;
    if (gauge.width !== Math.round(w * dpr)) {
      gauge.width = Math.round(w * dpr);
      gauge.height = Math.round(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    var val = current.download_mbps || 0;
    var max = Math.max(50, Math.ceil(Math.max(val, 50) / 50) * 50);
    var cx = w / 2, cy = h - 18, R = Math.min(w / 2 - 14, h - 30);
    var a0 = Math.PI, a1 = 2 * Math.PI;

    // grid ticks every 50 Mbps
    ctx.strokeStyle = "rgba(148,178,255,0.25)";
    ctx.fillStyle = "#8fa0b8";
    ctx.font = "9px 'JetBrains Mono', monospace";
    ctx.lineWidth = 1;
    for (var v = 0; v <= max; v += 50) {
      var ang = a0 + (v / max) * (a1 - a0);
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(ang) * R, cy + Math.sin(ang) * R);
      ctx.lineTo(cx + Math.cos(ang) * (R - 6), cy + Math.sin(ang) * (R - 6));
      ctx.stroke();
      ctx.fillText(String(v), cx + Math.cos(ang) * (R - 16) - 8, cy + Math.sin(ang) * (R - 16) + 3);
    }

    // value arc
    if (val > 0) {
      var frac = Math.min(1, val / max);
      ctx.beginPath();
      ctx.arc(cx, cy, R - 2, a0, a0 + frac * (a1 - a0));
      var grad = ctx.createLinearGradient(0, 0, w, 0);
      grad.addColorStop(0, "#22d3ee");
      grad.addColorStop(1, "#a78bfa");
      ctx.strokeStyle = grad;
      ctx.lineWidth = 9;
      ctx.lineCap = "round";
      ctx.stroke();
      ctx.lineCap = "butt";
    }

    ctx.fillStyle = "#e8eef8";
    ctx.font = "700 22px 'JetBrains Mono', monospace";
    ctx.textAlign = "center";
    ctx.fillText(current.download_mbps === null || current.download_mbps === undefined ? "--" : String(current.download_mbps), cx, cy - 8);
    ctx.fillStyle = "#8fa0b8";
    ctx.font = "10px 'Inter', sans-serif";
    ctx.fillText(t("speed.download") + " (Mbps)", cx, cy + 6);
  }

  function apply(s) {
    current = s;
    render();
  }

  function runTest() {
    var btn = document.getElementById("speedBtn");
    if (btn) { btn.disabled = true; }
    current.testing = true;
    render();
    window.CYBERMAP_API.postJSON("/api/speed/test", {})
      .then(function (res) { apply(res.data); })
      .catch(function () { current.testing = false; current.online = false; render(); });
  }

  function boot(state) {
    gauge = document.getElementById("gauge");
    if (!gauge) { return; }
    ctx = gauge.getContext("2d");
    apply(state.speed || {});
    var btn = document.getElementById("speedBtn");
    if (btn) { btn.addEventListener("click", runTest); }
    // F-05: first 1 MB test auto-runs 12 s after load
    if (!reduced || true) { setTimeout(function () { if (!current.download_mbps) { runTest(); } }, 12000); }
    document.addEventListener("cybermap:lang", render);
  }

  window.CYBERMAP_SPEED = { boot: boot, apply: apply, runTest: runTest };
})();
