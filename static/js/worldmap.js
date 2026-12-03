/* CyberMap AI - world map: equirectangular canvas with animated attack arcs,
   impact ripples, DPR-aware backing store (F-01), cached land layer invalidated
   on resize, bbox hover tooltip (A-02 documented) and per-type filter chips. */
(function () {
  "use strict";

  var canvas, ctx, land = null, landCanvas = null;
  var arcs = [];       // {slon,slat,dlon,dlat,t,speed,color,type}
  var ripples = [];    // {lon,lat,t,color}
  var countries = [];  // {iso,en,ar,bbox:[x,y,w,h]}
  var activeFilter = "all";
  var dpr = 1, W = 0, H = 0;
  var hover = null;
  var lastFrame = 0;
  var FPS_CAP = 24;    // raised to 60 unless perf-low
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function proj(lon, lat) {
    return { x: (lon + 180) / 360 * W, y: (90 - lat) / 180 * H };
  }

  function sevColor(sev) {
    var C = window.CYBERMAP_CHARTS && window.CYBERMAP_CHARTS.SEV_COLORS;
    return (C && C[sev]) || "#22d3ee";
  }

  function resize() {
    if (!canvas) { return; }
    var rect = canvas.getBoundingClientRect();
    dpr = window.devicePixelRatio || 1;
    // F-01: backing store must follow rect x DPR, never the 300x150 default
    canvas.width = Math.max(1, Math.round(rect.width * dpr));
    canvas.height = Math.max(1, Math.round(rect.height * dpr));
    W = rect.width; H = rect.height;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    landCanvas = null;              // invalidate cached land layer on resize...
    if (land) { buildLand(); }      // ...and rebuild it immediately (F-01 fix)
    buildBboxes();
  }

  function buildLand() {
    if (!land) { return; }
    landCanvas = document.createElement("canvas");
    landCanvas.width = canvas.width;
    landCanvas.height = canvas.height;
    var lc = landCanvas.getContext("2d");
    lc.setTransform(dpr, 0, 0, dpr, 0, 0);
    lc.fillStyle = "rgba(34, 211, 238, 0.10)";
    lc.strokeStyle = "rgba(148, 178, 255, 0.30)";
    lc.lineWidth = 0.5;
    land.features.forEach(function (f) {
      var polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates]
                : f.geometry.type === "MultiPolygon" ? f.geometry.coordinates : [];
      polys.forEach(function (poly) {
        poly.forEach(function (ring) {
          lc.beginPath();
          ring.forEach(function (pt, i) {
            var p = proj(pt[0], pt[1]);
            if (i === 0) { lc.moveTo(p.x, p.y); } else { lc.lineTo(p.x, p.y); }
          });
          lc.closePath();
          lc.fill();
          lc.stroke();
        });
      });
    });
  }

  function buildBboxes() {
    countries.forEach(function (c) {
      var p = proj(c.lon, c.lat);
      c.bbox = [p.x - 9, p.y - 9, 18, 18];
    });
  }

  function draw(ts) {
    if (!ctx) { return; }
    var cap = document.body.classList.contains("perf-low") ? FPS_CAP : 60;
    if (!reduced && ts - lastFrame < 1000 / cap) {
      requestAnimationFrame(draw);
      return;
    }
    lastFrame = ts;
    ctx.clearRect(0, 0, W, H);
    if (landCanvas) { ctx.drawImage(landCanvas, 0, 0, W, H); }

    // hover highlight (bbox, documented advisory A-02)
    if (hover) {
      ctx.fillStyle = "rgba(34, 211, 238, 0.15)";
      ctx.strokeStyle = "rgba(34, 211, 238, 0.6)";
      ctx.beginPath();
      ctx.rect(hover.bbox[0], hover.bbox[1], hover.bbox[2], hover.bbox[3]);
      ctx.fill(); ctx.stroke();
    }

    // arcs with comet heads (pixel positions re-projected per frame)
    for (var i = arcs.length - 1; i >= 0; i--) {
      var a = arcs[i];
      if (activeFilter !== "all" && a.type !== activeFilter) { arcs.splice(i, 1); continue; }
      a.t += a.speed * (reduced ? 4 : 1);
      var s0 = proj(a.slon, a.slat);
      var d0 = proj(a.dlon, a.dlat);
      var a_x0 = s0.x, a_y0 = s0.y, a_x1 = d0.x, a_y1 = d0.y;
      var p = a.t;
      // quadratic bezier: control point lifted perpendicular
      var mx = (a_x0 + a_x1) / 2, my = (a_y0 + a_y1) / 2;
      var dx = a_x1 - a_x0, dy = a_y1 - a_y0;
      var cx = mx - dy * 0.22, cy = my + dx * 0.22;
      function bez(t) {
        var u = 1 - t;
        return {
          x: u * u * a_x0 + 2 * u * t * cx + t * t * a_x1,
          y: u * u * a_y0 + 2 * u * t * cy + t * t * a_y1
        };
      }
      ctx.beginPath();
      ctx.moveTo(a_x0, a_y0);
      var steps = 24, endT = Math.min(1, p);
      for (var s = 1; s <= steps; s++) {
        var pt = bez(endT * s / steps);
        ctx.lineTo(pt.x, pt.y);
      }
      var faded = Math.max(0, 1 - p * 0.6);
      ctx.strokeStyle = "rgba(34, 211, 238, " + (0.35 * faded) + ")";
      ctx.lineWidth = 1.2;
      ctx.stroke();
      // comet head
      var head = bez(endT);
      ctx.beginPath();
      ctx.arc(head.x, head.y, 2.4, 0, Math.PI * 2);
      ctx.fillStyle = a.color;
      ctx.fill();
      if (p >= 1) {
        ripples.push({ lon: a.dlon, lat: a.dlat, t: 0, color: a.color });
        arcs.splice(i, 1);
      }
    }

    // impact ripples
    for (var r = ripples.length - 1; r >= 0; r--) {
      var rp = ripples[r];
      rp.t += reduced ? 0.2 : 0.03;
      if (rp.t >= 1) { ripples.splice(r, 1); continue; }
      var rpPx = proj(rp.lon, rp.lat);
      ctx.beginPath();
      ctx.arc(rpPx.x, rpPx.y, 3 + rp.t * 16, 0, Math.PI * 2);
      ctx.globalAlpha = 1 - rp.t;
      ctx.strokeStyle = rp.color;
      ctx.lineWidth = 1.6;
      ctx.stroke();
      ctx.globalAlpha = 1;
    }

    requestAnimationFrame(draw);
  }

  function addArc(eventObj) {
    if (!ctx || activeFilter !== "all" && eventObj.type !== activeFilter) { return; }
    if (eventObj.src_only) {
      // Live open-data events disclose attackers, not victims: draw an
      // origin pulse instead of a fabricated arc (docs/LIVE_FEED.md).
      ripples.push({
        lon: eventObj.src_lon, lat: eventObj.src_lat, t: 0,
        color: sevColor(eventObj.severity)
      });
      if (ripples.length > 120) { ripples.splice(0, ripples.length - 120); }
      return;
    }
    // store geographic coordinates - pixel positions are computed per frame,
    // so a resize re-projects live arcs instead of leaving them stranded
    arcs.push({
      slon: eventObj.src_lon, slat: eventObj.src_lat,
      dlon: eventObj.lon, dlat: eventObj.lat,
      t: 0, speed: 0.02 + Math.random() * 0.012,
      color: sevColor(eventObj.severity), type: eventObj.type,
      ev: eventObj
    });
    if (arcs.length > 60) { arcs.splice(0, arcs.length - 60); }
  }

  function buildChips(types) {
    var host = document.getElementById("typeChips");
    if (!host) { return; }
    host.textContent = "";
    var mk = function (label, value, active) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "chip" + (active ? " active" : "");
      b.textContent = label;
      b.setAttribute("aria-pressed", active ? "true" : "false");
      b.addEventListener("click", function () {
        activeFilter = value;
        window.CYBERMAP_WORLDMAP.filter = activeFilter;
        buildChips(types);
      });
      host.appendChild(b);
    };
    mk(window.CYBERMAP_I18N.t("filters.all"), "all", activeFilter === "all");
    types.forEach(function (ty) {
      var label = window.CYBERMAP_I18N.lang === "ar" ? ty.ar : ty.en;
      mk(label, ty.key, activeFilter === ty.key);
    });
  }

  function tooltipFor(c) {
    var tip = document.getElementById("mapTooltip");
    if (!tip) { return; }
    if (!c) { tip.hidden = true; return; }
    tip.hidden = false;
    tip.textContent = "";
    var title = document.createElement("div");
    title.className = "t-title";
    title.textContent = window.CYBERMAP_I18N.lang === "ar" ? c.ar : c.en;
    var sub = document.createElement("div");
    sub.className = "t-sub";
    sub.textContent = c.iso + " - " + (window.CYBERMAP_I18N.lang === "ar" ? "دولة على الخريطة" : "country on the map");
    tip.appendChild(title);
    tip.appendChild(sub);
    var rect = canvas.getBoundingClientRect();
    tip.style.left = Math.min(rect.width - 200, c.bbox[0] + 14) + "px";
    tip.style.top = (c.bbox[1] + 14) + "px";
  }

  function boot(state) {
    canvas = document.getElementById("worldmap");
    if (!canvas) { return; }
    ctx = canvas.getContext("2d");
    resize();
    window.addEventListener("resize", resize);
    canvas.addEventListener("mousemove", function (ev) {
      var rect = canvas.getBoundingClientRect();
      var x = ev.clientX - rect.left, y = ev.clientY - rect.top;
      hover = null;
      for (var i = 0; i < countries.length; i++) {
        var b = countries[i].bbox;
        if (x >= b[0] && x <= b[0] + b[2] && y >= b[1] && y <= b[1] + b[3]) {
          hover = countries[i];
          break;
        }
      }
      tooltipFor(hover);
    });
    canvas.addEventListener("mouseleave", function () { hover = null; tooltipFor(null); });

    fetch("/static/data/world.json").then(function (r) { return r.json(); })
      .then(function (geo) {
        land = geo;
        buildLand();
      });

    if (state.recent) {
      state.recent.slice(-24).forEach(addArc);
    }
    buildChips(state.types || []);
    countries = (state.top_sources || []).map(function (c) {
      return { iso: c.iso, en: c.en, ar: c.ar, lon: c.lon, lat: c.lat };
    });
    buildBboxes();
    requestAnimationFrame(draw);

    document.addEventListener("cybermap:attacks", function (ev) {
      (ev.detail || []).forEach(addArc);
    });
    document.addEventListener("cybermap:lang", function () {
      buildChips(window.CYBERMAP_LAST_STATE ? window.CYBERMAP_LAST_STATE.types : []);
      tooltipFor(null);
    });
    document.addEventListener("cybermap:state", function (ev) {
      buildChips(ev.detail.types || []);
    });
  }

  window.CYBERMAP_WORLDMAP = { boot: boot, resize: resize, filter: "all" };
})();
