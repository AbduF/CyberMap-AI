/* CyberMap AI - i18n: loads EN/AR dictionaries, applies dir + persistence.
   Keys are flat and shared with the data-i18n attributes in index.html. */
(function () {
  "use strict";

  var DICTS = { en: null, ar: null };
  var state = { lang: localStorage.getItem("cybermap.lang") || "en" };
  var readyResolve;
  var ready = new Promise(function (resolve) { readyResolve = resolve; });

  function t(key) {
    var d = DICTS[state.lang] || DICTS.en || {};
    return d[key] || (DICTS.en && DICTS.en[key]) || key;
  }

  function applyStatic() {
    var nodes = document.querySelectorAll("[data-i18n]");
    for (var i = 0; i < nodes.length; i++) {
      nodes[i].textContent = t(nodes[i].getAttribute("data-i18n"));
    }
    var ph = document.querySelectorAll("[data-i18n-ph]");
    for (var j = 0; j < ph.length; j++) {
      ph[j].setAttribute("placeholder", t(ph[j].getAttribute("data-i18n-ph")));
    }
    var aria = document.querySelectorAll("[data-aria-i18n]");
    for (var k = 0; k < aria.length; k++) {
      aria[k].setAttribute("aria-label", t(aria[k].getAttribute("data-aria-i18n")));
    }
    var html = document.documentElement;
    if (state.lang === "ar") { html.lang = "ar"; html.dir = "rtl"; }
    else { html.lang = "en"; html.dir = "ltr"; }
    var btn = document.getElementById("langBtn");
    if (btn) { btn.textContent = t("lang.switch"); }
  }

  function setLang(lang) {
    state.lang = lang === "ar" ? "ar" : "en";
    localStorage.setItem("cybermap.lang", state.lang);
    applyStatic();
    document.dispatchEvent(new CustomEvent("cybermap:lang", { detail: { lang: state.lang } }));
  }

  function fetchJSON(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) { throw new Error("i18n fetch " + r.status); }
      return r.json();
    });
  }

  var loads = Promise.all([
    fetchJSON("/static/i18n/en.json"),
    fetchJSON("/static/i18n/ar.json")
  ]).then(function (res) {
    DICTS.en = res[0];
    DICTS.ar = res[1];
    applyStatic();
    readyResolve();
  }).catch(function () {
    readyResolve(); // resolve even on failure - keys fall back to raw text
  });

  window.CYBERMAP_I18N = {
    get lang() { return state.lang; },
    t: t,
    setLang: setLang,
    ready: ready,
    keys: function () { return Object.keys(DICTS.en || {}); }
  };
})();
