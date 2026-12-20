/* =========================================================
   Studia — tryb offline: rejestracja service workera (../sw.js).
   Na stronie przedmiotu dostępnego offline (metodologia) pokazuje,
   czy notatki są już zapisane w urządzeniu.
   ========================================================= */
(function () {
  "use strict";
  if (!("serviceWorker" in navigator)) return;
  var me = document.currentScript;
  var swUrl = new URL("../sw.js", me ? me.src : location.href);
  var OFFLINE = ["metodologia"];

  window.addEventListener("load", function () {
    navigator.serviceWorker.register(swUrl.href).catch(function () {});
  });

  // komunikat tylko na stronie głównej przedmiotu offline
  var m = location.pathname.match(/\/([^\/]+)\/(?:index\.html)?$/);
  if (!m || OFFLINE.indexOf(m[1]) < 0) return;
  var dir = m[1];
  var hero = document.querySelector("header.hero") || document.querySelector("header.st-hero");
  if (!hero) return;
  var p = document.createElement("p");
  p.className = "st-offline";
  p.setAttribute("role", "status");
  p.textContent = "Zapisywanie notatek do użytku offline…";
  hero.appendChild(p);

  function ask(reg, tries) {
    var sw = reg.active;
    if (!sw) return;
    var ch = new MessageChannel();
    ch.port1.onmessage = function (e) {
      var s = e.data;
      if (s.have >= s.total) {
        p.classList.add("ok");
        p.textContent = "✓ Dostępne offline: wszystkie notatki, fiszki i testy z tego przedmiotu działają bez internetu (także w trybie samolotowym).";
      } else if (tries < 20) {
        p.textContent = "Zapisywanie notatek do użytku offline… " + s.have + " z " + s.total;
        setTimeout(function () { ask(reg, tries + 1); }, 1500);
      } else {
        p.textContent = "Nie wszystko zapisano offline (" + s.have + " z " + s.total + "). Otwórz tę stronę ponownie z internetem.";
      }
    };
    sw.postMessage({ type: "status", dir: dir }, [ch.port2]);
  }
  navigator.serviceWorker.ready.then(function (reg) { ask(reg, 0); });
})();
