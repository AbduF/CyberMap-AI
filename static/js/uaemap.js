/* CyberMap AI - UAE mini map: simplified outline, pulsing emirate markers,
   latest-hits feed (aria-live). All text via textContent (XSS-safe). */
(function () {
  "use strict";

  var canvas, ctx, outline = null;
  var markers = {};        // emirateKey -> pulse timestamp
  var dpr = 1, W = 0, H = 0;
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // UAE bounding box for projection
  var LON0 = 51.0, LON1 = 56.6, LAT0 = 22.4, LAT1 = 26.6;

  function proj(lon, lat) {
    return {
      x: (lon - LON0) / (LON1 - LON0) * (W - 24) + 12,
      y: (LAT1 - lat) / (LAT1 - LAT0) * (H - 24) + 12
    };
  }

  function sevColor(sev) {
    var C = window.CYBERMAP_CHARTS && window.CYBERMAP_CHARTS.SEV_COLORS;
    return (C && C[sev]) || "#22d3ee";
  }

  function resize() {
    if (!canvas) { return; }
    var rect = canvas.getBoundingClientRect();
    dpr = window.devicePixelRatio || 1;
    canvas.width = Math.max(1, Math.round(rect.width * dpr));
    canvas.height = Math.max(1, Math.round(rect.height * dpr));
    W = rect.width; H = rect.height;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function draw() {
    if (!ctx) { return; }
    ctx.clearRect(0, 0, W, H);
    if (outline) {
      ctx.beginPath();
      outline.forEach(function (pt, i) {
        var p = proj(pt[0], pt[1]);
        if (i === 0) { ctx.moveTo(p.x, p.y); } else { ctx.lineTo(p.x, p.y); }
      });
      ctx.closePath();
      ctx.fillStyle = "rgba(34, 211, 238, 0.10)";
      ctx.fill();
      ctx.strokeStyle = "rgba(34, 211, 238, 0.55)";
      ctx.lineWidth = 1.4;
      ctx.stroke();
    }
    var now = performance.now();
    Object.keys(markers).forEach(function (key) {
      var age = (now - markers[key]) / 1400;
      if (age > 1) { return; }
      var m = findEmirate(key);
      if (!m) { return; }
      var p = proj(m.lon, m.lat);
      ctx.beginPath();
      ctx.arc(p.x, p.y, 3 + age * 14, 0, Math.PI * 2);
      ctx.globalAlpha = 1 - age;
      ctx.strokeStyle = "rgba(244, 114, 182, 0.9)";
      ctx.lineWidth = 1.6;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(p.x, p.y, 3, 0, Math.PI * 2);
      ctx.fillStyle = "#f472b6";
      ctx.fill();
      ctx.globalAlpha = 1;
    });
    if (!reduced) { requestAnimationFrame(draw); }
  }

  function findEmirate(key) {
    return (window.CYBERMAP_EMIRATES || []).filter(function (e) { return e.key === key; })[0];
  }

  function relTime(ageMin) {
    var lang = window.CYBERMAP_I18N.lang;
    if (lang === "ar") { return "الآن"; }
    return "now";
  }

  function addHits(hits) {
    var list = document.getElementById("uaeFeed");
    if (!list) { return; }
    var empty = list.querySelector(".uae-empty");
    if (empty) { empty.remove(); }
    (hits || []).forEach(function (hit) {
      markers[hit.emirate_key] = performance.now();
      var li = document.createElement("li");
      var dot = document.createElement("i");
      dot.className = "dot sev-" + hit.severity;
      var mid = document.createElement("span");
      var city = document.createElement("span");
      city.className = "u-city";
      city.textContent = window.CYBERMAP_I18N.lang === "ar" ? hit.city_ar : hit.city_en;
      var meta = document.createElement("span");
      meta.className = "u-meta";
      meta.textContent = (window.CYBERMAP_I18N.lang === "ar" ? hit.type_ar : hit.type_en)
        + " ← " + (window.CYBERMAP_I18N.lang === "ar" ? hit.src_ar : hit.src_en);
      mid.appendChild(city);
      mid.appendChild(meta);
      var t = document.createElement("span");
      t.className = "u-meta mono";
      t.textContent = relTime(hit.age_min);
      li.appendChild(dot);
      li.appendChild(mid);
      li.appendChild(t);
      list.insertBefore(li, list.firstChild);
      while (list.children.length > 12) { list.removeChild(list.lastChild); }
    });
    if (!reduced) { requestAnimationFrame(draw); }
  }

  function renderMeta(state) {
    var list = document.getElementById("uaeFeed");
    if (list && state.uae_hits && state.uae_hits.length) {
      addHits(state.uae_hits.slice(-6));
    } else if (list && !list.children.length) {
      var li = document.createElement("li");
      li.className = "uae-empty";
      li.textContent = window.CYBERMAP_I18N.t("uae.empty");
      list.appendChild(li);
    }
  }

  function boot(state) {
    canvas = document.getElementById("uaemap");
    if (!canvas) { return; }
    ctx = canvas.getContext("2d");
    resize();
    window.addEventListener("resize", resize);
    fetch("/static/data/uae.json").then(function (r) { return r.json(); })
      .then(function (geo) {
        outline = geo.outline;
        requestAnimationFrame(draw);
      });
    window.CYBERMAP_EMIRATES = state.emirates || [];
    renderMeta(state);
    document.addEventListener("cybermap:uae", function (ev) { addHits(ev.detail || []); });
    document.addEventListener("cybermap:lang", function () {
      if (window.CYBERMAP_LAST_STATE) { renderMeta(window.CYBERMAP_LAST_STATE); }
    });
    requestAnimationFrame(draw);
  }

  window.CYBERMAP_UAEMAP = { boot: boot, addHits: addHits };
})();
