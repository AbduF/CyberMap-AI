/* CyberMap AI - API + SSE client.
   One /api/state bootstrap for instant first paint, then SSE takes over.
   Connection dot: Connected -> Reconnecting -> Connected (retry: 3000). */
(function () {
  "use strict";

  var connState = "connected";

  function conn(state) {
    connState = state;
    var dot = document.getElementById("connDot");
    var label = document.getElementById("connLabel");
    if (!dot || !label || !window.CYBERMAP_I18N) { return; }
    dot.className = "live-dot" + (state === "reconnecting" ? " warn" : state === "offline" ? " bad" : "");
    label.textContent = window.CYBERMAP_I18N.t(
      state === "reconnecting" ? "status.reconnecting" : state === "offline" ? "status.offline" : "status.connected");
  }

  document.addEventListener("cybermap:lang", function () { conn(connState); });

  function emit(name, detail) {
    document.dispatchEvent(new CustomEvent(name, { detail: detail }));
  }

  function fetchState() {
    return fetch("/api/state").then(function (r) {
      if (!r.ok) { throw new Error("state " + r.status); }
      return r.json();
    });
  }

  function openStream() {
    var es = new EventSource("/api/stream");
    es.onopen = function () { conn("connected"); };
    es.onerror = function () { conn("reconnecting"); };
    es.addEventListener("attacks", function (ev) {
      try { emit("cybermap:attacks", JSON.parse(ev.data).events); } catch (e) { /* skip bad frame */ }
    });
    es.addEventListener("uae", function (ev) {
      try { emit("cybermap:uae", JSON.parse(ev.data).hits); } catch (e) { /* skip */ }
    });
    es.addEventListener("stats", function (ev) {
      try { emit("cybermap:stats", JSON.parse(ev.data)); } catch (e) { /* skip */ }
    });
    return es;
  }

  function postJSON(url, body) {
    return fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {})
    }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, status: r.status, data: j }; }); });
  }

  window.CYBERMAP_API = {
    fetchState: fetchState,
    openStream: openStream,
    postJSON: postJSON,
    conn: conn
  };
})();
