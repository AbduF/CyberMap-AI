/* CyberMap AI - bootstrap: instant first paint from /api/state, then SSE.
   Wires news tabs, language switching, clock and perf-low auto-degradation. */
(function () {
  "use strict";

  var currentTab = "uae";

  function setText(id, text) {
    var el = document.getElementById(id);
    if (el) { el.textContent = text; }
  }

  /* ------------------------------------------------------------- news */
  function renderNews(state) {
    var list = document.getElementById("newsList");
    if (!list) { return; }
    var badge = document.getElementById("newsBadge");
    if (badge) {
      var live = state.news && state.news.live;
      badge.textContent = window.CYBERMAP_I18N.t(live ? "news.live" : "news.cached");
      badge.className = "badge-live" + (live ? "" : " cached");
    }
    list.textContent = "";
    var items = (state.news && state.news.items && state.news.items[currentTab]) || [];
    var lang = window.CYBERMAP_I18N.lang;
    // F-04: per-language filter with graceful behavior when fewer than 3 items
    var filtered = items.filter(function (i) { return i.lang === lang; });
    if (!filtered.length) {
      var li0 = document.createElement("li");
      li0.className = "news-empty";
      li0.textContent = window.CYBERMAP_I18N.t("news.empty");
      list.appendChild(li0);
      return;
    }
    filtered.slice(0, 5).forEach(function (item) {
      var li = document.createElement("li");
      if (item.url) {
        var a = document.createElement("a");
        a.href = item.url;
        a.target = "_blank";
        a.rel = "noopener";
        a.textContent = item.title;
        li.appendChild(a);
      } else {
        var span = document.createElement("span");
        span.className = "n-title";
        span.textContent = item.title;
        li.appendChild(span);
      }
      var meta = document.createElement("div");
      meta.className = "news-meta";
      var src = document.createElement("span");
      src.textContent = item.source;
      var age = document.createElement("span");
      age.textContent = item.age_min !== undefined ? (item.age_min + " min") : "";
      meta.appendChild(src);
      meta.appendChild(age);
      li.appendChild(meta);
      list.appendChild(li);
    });
  }

  function bindTabs(state) {
    var uae = document.getElementById("tabUae");
    var glob = document.getElementById("tabGlobal");
    if (!uae || !glob) { return; }
    uae.addEventListener("click", function () { setTab("uae"); });
    glob.addEventListener("click", function () { setTab("global"); });
    function setTab(tab) {
      currentTab = tab;
      uae.setAttribute("aria-selected", tab === "uae" ? "true" : "false");
      glob.setAttribute("aria-selected", tab === "global" ? "true" : "false");
      renderNews(window.CYBERMAP_LAST_STATE || state);
    }
    document.addEventListener("cybermap:lang", function () {
      renderNews(window.CYBERMAP_LAST_STATE || state);
    });
  }

  /* ------------------------------------------------------- feed mode UI */
  function renderFeed(s) {
    var feed = (s && s.feed) || {};
    var live = feed.mode === "live";
    var badge = document.getElementById("feedBadge");
    if (badge && window.CYBERMAP_I18N) {
      badge.textContent = window.CYBERMAP_I18N.t(live ? "badge.live" : "badge.simulated");
      badge.className = live ? "badge-live" : "badge-sim";
    }
    var mode = document.getElementById("systemMode");
    if (mode && window.CYBERMAP_I18N) {
      if (live) {
        var p = feed.providers || {};
        var provs = [];
        if (p.dshield_topports || p.dshield_topips) { provs.push("DShield/ISC"); }
        if (p.abuse_ch_feodo) { provs.push("abuse.ch"); }
        mode.textContent = window.CYBERMAP_I18N.t("system.mode.live") +
          (provs.length ? " (" + provs.join(" + ") + ")" : "");
      } else {
        mode.textContent = window.CYBERMAP_I18N.t("system.mode");
      }
    }
    var chip = document.getElementById("uaeSimBadge");
    if (chip) { chip.hidden = !live; }
  }

  /* ------------------------------------------------------------- clock */
  function startClock() {
    var el = document.getElementById("clock");
    if (!el) { return; }
    function tick() {
      var d = new Date();
      function p(n) { return n < 10 ? "0" + n : String(n); }
      el.textContent = p(d.getHours()) + ":" + p(d.getMinutes()) + ":" + p(d.getSeconds());
    }
    tick();
    setInterval(tick, 1000);
  }

  /* ------------------------------------------------------------- perf */
  function detectPerf() {
    if (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4) {
      document.body.classList.add("perf-low");
      setText("perfMode", window.CYBERMAP_I18N.t("system.perf.low"));
    }
  }

  /* ------------------------------------------------------------- boot */
  function boot() {
    startClock();
    // language toggle: EN <-> AR with persisted preference
    var langBtn = document.getElementById("langBtn");
    if (langBtn) {
      langBtn.addEventListener("click", function () {
        window.CYBERMAP_I18N.setLang(window.CYBERMAP_I18N.lang === "en" ? "ar" : "en");
      });
    }
    window.CYBERMAP_API.fetchState().then(function (state) {
      window.CYBERMAP_LAST_STATE = state;
      window.CYBERMAP_LAST_BADGE = state.assistant ? state.assistant.mode : "local";
      document.dispatchEvent(new CustomEvent("cybermap:state", { detail: state }));
      window.CYBERMAP_WORLDMAP.boot(state);
      window.CYBERMAP_UAEMAP.boot(state);
      window.CYBERMAP_CHAT.boot(state);
      window.CYBERMAP_SPEED.boot(state);
      bindTabs(state);
      renderNews(state);
      renderFeed(state);
      document.addEventListener("cybermap:stats", function (ev) {
        renderFeed(ev.detail);
      });
      document.addEventListener("cybermap:lang", function () {
        renderFeed(window.CYBERMAP_LAST_STATE);
      });
      window.CYBERMAP_API.openStream();
    }).catch(function () {
      window.CYBERMAP_API.conn("offline");
    });
    detectPerf();
  }

  if (window.CYBERMAP_I18N && window.CYBERMAP_I18N.ready) {
    window.CYBERMAP_I18N.ready.then(boot).catch(boot);
  } else {
    boot();
  }
})();
