/* CyberMap AI - KPIs, threat pill, donut, ranked bars, forecast card. */
(function () {
  "use strict";

  var SEV_COLORS = {
    low: "#22c55e", medium: "#eab308", high: "#f97316", critical: "#ef4444"
  };
  var ACCENTS = ["#22d3ee", "#a78bfa", "#f472b6", "#22c55e", "#eab308",
                 "#f97316", "#38bdf8", "#c084fc", "#fb7185", "#4ade80",
                 "#fbbf24", "#60a5fa"];

  function t(key) { return window.CYBERMAP_I18N.t(key); }
  function name(item) { return window.CYBERMAP_I18N.lang === "ar" ? item.ar : item.en; }

  /* live mode: the KPI shows the REAL reported rate from the open feeds,
     while the canvas draws a scaled-down representative trickle */
  function rateOf(s) {
    var feed = (s && s.feed) || {};
    if (feed.mode === "live" && feed.real_rate_per_min) { return feed.real_rate_per_min; }
    return s.rate;
  }

  function fmtInt(n) {
    return (n || 0).toLocaleString(window.CYBERMAP_I18N.lang === "ar" ? "en" : "en");
  }

  function renderKpis(s) {
    setText("kpiRate", fmtInt(Math.round(rateOf(s))));
    setText("kpiSources", fmtInt(s.active_sources));
    setText("kpiUae", fmtInt(s.uae_total));
    setText("kpiEvents", fmtInt(s.events_total));
    var up = s.uptime_s || 0;
    var h = Math.floor(up / 3600), m = Math.floor((up % 3600) / 60), sec = up % 60;
    setText("kpiUptime", (h ? h + "h " : "") + m + "m " + sec + "s");
    var pill = document.getElementById("kpiThreat");
    if (pill) {
      pill.textContent = s.threat.level;
      pill.className = "kpi-value threat-pill t-" + s.threat.level;
    }
  }

  function renderDonut(types) {
    var cv = document.getElementById("donut");
    if (!cv) { return; }
    var ctx = cv.getContext("2d");
    var dpr = window.devicePixelRatio || 1;
    if (cv.width !== 150 * dpr) { cv.width = 150 * dpr; cv.height = 150 * dpr; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, 150, 150);
    var total = types.reduce(function (a, x) { return a + x.count; }, 0) || 1;
    var start = -Math.PI / 2;
    types.forEach(function (x, i) {
      var ang = (x.count / total) * Math.PI * 2;
      ctx.beginPath();
      ctx.arc(75, 75, 58, start, start + Math.max(ang, 0.02));
      ctx.strokeStyle = ACCENTS[i % ACCENTS.length];
      ctx.lineWidth = 14;
      ctx.stroke();
      start += ang;
    });
    ctx.beginPath();
    ctx.arc(75, 75, 40, 0, Math.PI * 2);
    ctx.fillStyle = "#0a1122";
    ctx.fill();
    ctx.fillStyle = "#e8eef8";
    ctx.font = "700 16px 'JetBrains Mono', monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(fmtInt(total), 75, 75);
  }

  function renderTypeList(types) {
    var ol = document.getElementById("typeList");
    if (!ol) { return; }
    ol.textContent = "";
    var top = types.slice(0, 6);
    var max = top.length ? top[0].count : 1;
    top.forEach(function (x, i) {
      var li = document.createElement("li");
      var line = document.createElement("div");
      line.className = "type-line";
      var nm = document.createElement("span");
      nm.textContent = name(x);
      var cnt = document.createElement("span");
      cnt.className = "type-count mono";
      cnt.textContent = fmtInt(x.count);
      line.appendChild(nm);
      line.appendChild(cnt);
      var track = document.createElement("div");
      track.className = "bar-track";
      var fill = document.createElement("div");
      fill.className = "bar-fill";
      fill.style.background = ACCENTS[i % ACCENTS.length];
      requestAnimationFrame(function () { fill.style.width = (x.count / max * 100) + "%"; });
      track.appendChild(fill);
      li.appendChild(line);
      li.appendChild(track);
      ol.appendChild(li);
    });
  }

  function renderBars(id, items, emptyKey) {
    var ol = document.getElementById(id);
    if (!ol) { return; }
    ol.textContent = "";
    if (!items.length) {
      var li0 = document.createElement("li");
      li0.className = "bars-empty";
      li0.textContent = t(emptyKey || "targets.empty");
      ol.appendChild(li0);
      return;
    }
    var max = items.length ? items[0].count : 1;
    items.forEach(function (x) {
      var li = document.createElement("li");
      var iso = document.createElement("span");
      iso.className = "iso";
      iso.textContent = x.iso;
      var wrap = document.createElement("div");
      wrap.className = "name";
      wrap.textContent = name(x);
      var track = document.createElement("div");
      track.className = "bar-track";
      var fill = document.createElement("div");
      fill.className = "bar-fill";
      fill.style.background = "linear-gradient(90deg, var(--cyan), var(--violet))";
      requestAnimationFrame(function () { fill.style.width = (x.count / max * 100) + "%"; });
      track.appendChild(fill);
      wrap.appendChild(track);
      var val = document.createElement("span");
      val.className = "val";
      val.textContent = fmtInt(x.count);
      li.appendChild(iso);
      li.appendChild(wrap);
      li.appendChild(val);
      ol.appendChild(li);
    });
  }

  function renderForecast(f) {
    setText("fcVolume", fmtInt(f.expected_volume));
    setText("fcConf", Math.round((f.confidence || 0) * 100) + "%");
    setText("fcTrendVal", t("forecast.trend." + f.trend));
    var vecs = (f.likely_vectors || []).map(function (v) {
      var ty = window.CYBERMAP_TYPES && window.CYBERMAP_TYPES[v.key];
      var label = ty ? (window.CYBERMAP_I18N.lang === "ar" ? ty.ar : ty.en) : v.key;
      return label + " " + Math.round(v.share * 100) + "%";
    }).join(", ");
    setText("fcVectors", vecs || "--");
  }

  function setText(id, text) {
    var el = document.getElementById(id);
    if (el) { el.textContent = text; }
  }

  document.addEventListener("cybermap:state", function (ev) {
    var s = ev.detail;
    renderKpis(s);
    renderDonut(s.types);
    renderTypeList(s.types);
    renderBars("srcList", s.top_sources, "targets.empty");
    renderBars("dstList", s.top_targets, "targets.empty");
    renderForecast(s.forecast);
    window.CYBERMAP_TYPES = {};
    s.types.forEach(function (x) { window.CYBERMAP_TYPES[x.key] = x; });
  });

  document.addEventListener("cybermap:stats", function (ev) {
    var s = ev.detail;
    setText("kpiRate", fmtInt(Math.round(rateOf(s))));
    setText("kpiUae", fmtInt(s.uae_total));
    setText("kpiEvents", fmtInt(s.events_total));
    var pill = document.getElementById("kpiThreat");
    if (pill) {
      pill.textContent = s.threat.level;
      pill.className = "kpi-value threat-pill t-" + s.threat.level;
    }
  });

  document.addEventListener("cybermap:lang", function () {
    // re-render text-heavy nodes in the new language with last known data
    if (window.CYBERMAP_LAST_STATE) {
      var s = window.CYBERMAP_LAST_STATE;
      renderKpis(s);
      renderTypeList(s.types);
      renderBars("srcList", s.top_sources, "targets.empty");
      renderBars("dstList", s.top_targets, "targets.empty");
      renderForecast(s.forecast);
    }
  });

  window.CYBERMAP_CHARTS = { renderKpis: renderKpis, renderDonut: renderDonut, SEV_COLORS: SEV_COLORS };
})();
