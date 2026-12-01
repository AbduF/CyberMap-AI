/* CyberMap AI - chat: quick chips send stable intent keys (F-02) and the
   handler reads the live CYBERMAP_I18N.lang, never a stale captured string. */
(function () {
  "use strict";

  var log, form, input, typing, badge;

  function bubble(kind, text) {
    var div = document.createElement("div");
    div.className = "bubble " + kind;
    div.textContent = text;           // textContent only - XSS-safe
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
    return div;
  }

  function setBadge(mode) {
    if (!badge) { return; }
    badge.textContent = window.CYBERMAP_I18N.t(mode === "ai" ? "chat.badge.ai" : "chat.badge.local");
  }

  function send(text) {
    if (!text || !text.trim()) { return; }
    bubble("user", text);
    input.value = "";
    typing.hidden = false;
    var lang = window.CYBERMAP_I18N.lang;   // live read at send time (F-02)
    window.CYBERMAP_API.postJSON("/api/chat", { message: text, lang: lang })
      .then(function (res) {
        typing.hidden = true;
        if (!res.ok) {
          bubble("bot", res.data && res.data.error ? res.data.error : "error " + res.status);
          return;
        }
        setBadge(res.data.mode);
        bubble("bot", res.data.reply);
      })
      .catch(function () {
        typing.hidden = true;
        bubble("bot", window.CYBERMAP_I18N.lang === "ar" ? "تعذر الاتصال بالخادم" : "Server unreachable");
      });
  }

  function boot(state) {
    log = document.getElementById("chatLog");
    form = document.getElementById("chatForm");
    input = document.getElementById("chatInput");
    typing = document.getElementById("typing");
    badge = document.getElementById("chatBadge");
    if (!log || !form) { return; }

    if (state.assistant) { setBadge(state.assistant.mode); }

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      send(input.value);
    });

    // chips: data-q carries stable keys (F-02 contract); the localized sentence
    // comes from the live dictionary at click time
    var chips = document.querySelectorAll("#chipQ .q-chip");
    for (var i = 0; i < chips.length; i++) {
      chips[i].addEventListener("click", function () {
        var key = this.getAttribute("data-q");
        if (!key) { return; }
        send(window.CYBERMAP_I18N.t("chat.q." + key));
      });
    }

    // seed a first situation report locally (no server round-trip needed)
    bubble("bot", window.CYBERMAP_I18N.lang === "ar"
      ? "جاهز. اسألني عن الوضع أو التوقّع أو النصائح."
      : "Ready. Ask me for the situation, the forecast or security tips.");
  }

  document.addEventListener("cybermap:lang", function () {
    if (badge && window.CYBERMAP_LAST_BADGE) { setBadge(window.CYBERMAP_LAST_BADGE); }
  });

  window.CYBERMAP_CHAT = { boot: boot, send: send, setBadge: setBadge };
})();
