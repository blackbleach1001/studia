/* Studia — service worker (plik generowany: tools/build_offline.py z tools/src/sw.template.js).
   Przy instalacji zapisuje w urządzeniu wszystkie strony przedmiotów offline + assets,
   więc notatki działają w trybie samolotowym. Strony: najpierw sieć (świeża wersja),
   bez sieci — kopia z pamięci. Pliki: najpierw kopia, w tle odświeżenie. */
var VERSION = "4b61e374ed";
var CACHE = "studia-" + VERSION;
var RUNTIME = "studia-runtime";
var PRECACHE = ["./", "metodologia/", "index.html", "metodologia/baza.html", "metodologia/cwiczenia-1.html", "metodologia/cwiczenia-2-fiszki.html", "metodologia/cwiczenia-2.html", "metodologia/cwiczenia-3-fiszki.html", "metodologia/cwiczenia-3.html", "metodologia/cwiczenia-4-fiszki.html", "metodologia/cwiczenia-4.html", "metodologia/cwiczenia-5-fiszki.html", "metodologia/cwiczenia-5.html", "metodologia/fiszki.html", "metodologia/index.html", "metodologia/makieta.html", "metodologia/notatki-fiszki.html", "metodologia/notatki.html", "metodologia/raportowanie.html", "metodologia/sesja.html", "metodologia/sym-cwiczenia-1.html", "metodologia/sym-wyklad-1.html", "metodologia/test.html", "metodologia/trening.html", "metodologia/wyklad-1.html", "metodologia/wyklad-2.html", "metodologia/wyklad-3-fiszki.html", "metodologia/wyklad-3.html", "metodologia/wyklad-4-fiszki.html", "metodologia/wyklad-4.html", "metodologia/wyklad-5-fiszki.html", "metodologia/wyklad-5.html", "metodologia/wyklad-6-fiszki.html", "metodologia/wyklad-6.html", "metodologia/wyklad-7-fiszki.html", "metodologia/wyklad-7.html", "metodologia/wyklad-8-fiszki.html", "metodologia/wyklad-8.html", "metodologia/zaliczenie.html", "metodologia/cards.js", "assets/baza-index.js?v=5f445906", "assets/baza.js?v=224c5f5e", "assets/cards-index.js?v=d2b776e3", "assets/check.js?v=23cf51fb", "assets/czytanie.css?v=e8186382", "assets/czytanie.js?v=007bd1ac", "assets/flashcards.js?v=76b8deb4", "assets/glossary-index.js?v=40861600", "assets/home.js?v=25f9fbe2", "assets/icon-180.png", "assets/models.css?v=05fd25c6", "assets/models.js?v=4c123b1c", "assets/offline.js", "assets/overlay.css?v=18c219a3", "assets/plan-data.js?v=2ee93eb9", "assets/plan.css?v=0611cc9c", "assets/plan.js?v=af14c7bc", "assets/pojecia.js?v=35bf4e0d", "assets/pro.css?v=ec8e35d0", "assets/pro.js?v=a4b6b162", "assets/reader.css", "assets/reader.js?v=ac31faef", "assets/search-index.js?v=55a016b2", "assets/sesja-legacy.css?v=5d086602", "assets/sesja.css?v=bb6035fa", "assets/sesja.js?v=90983177", "assets/sim.css?v=58cab1e2", "assets/sim.js?v=89b7525c", "assets/srs.js?v=304c63b2", "assets/study.css?v=7c6b1c0b", "assets/test.js?v=8bbe09a4", "assets/offline.js?v=5ba93420"];

self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    // pojedynczo, z pominięciem pamięci HTTP — jeden brakujący plik nie psuje całości
    return Promise.all(PRECACHE.map(function (u) {
      return fetch(new Request(u, { cache: "reload" })).then(function (r) {
        if (r.ok) return c.put(u, r);
      }).catch(function () {});
    }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE && k !== RUNTIME; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

function fromCache(req) {
  return caches.match(req).then(function (r) {
    return r || caches.match(req, { ignoreSearch: true });
  });
}
function store(req, res) {
  if (res && (res.ok || res.type === "opaque")) {
    var copy = res.clone();
    caches.open(RUNTIME).then(function (c) { c.put(req, copy); });
  }
  return res;
}

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var url = new URL(req.url);
  var fonts = /fonts\.(googleapis|gstatic)\.com$/.test(url.hostname);
  if (url.origin !== location.origin && !fonts) return;

  if (req.mode === "navigate") {
    // strona: sieć z limitem czasu, potem kopia
    e.respondWith(new Promise(function (resolve) {
      var done = false;
      var t = setTimeout(function () {
        fromCache(req).then(function (r) { if (r && !done) { done = true; resolve(r); } });
      }, 3000);
      fetch(req).then(function (res) {
        store(req, res);
        if (!done) { done = true; clearTimeout(t); resolve(res); }
      }).catch(function () {
        fromCache(req).then(function (r) {
          if (!done) { done = true; clearTimeout(t); resolve(r || new Response("Brak połączenia, a tej strony nie zapisano offline.", { status: 503, headers: { "Content-Type": "text/plain; charset=utf-8" } })); }
        });
      });
    }));
    return;
  }

  // pliki: kopia od razu, w tle odświeżenie; bez kopii — sieć
  e.respondWith(caches.match(req).then(function (hit) {
    var net = fetch(req).then(function (res) { return store(req, res); });
    if (hit) { net.catch(function () {}); return hit; }
    return net.catch(function () { return fromCache(req); });
  }));
});

/* stan dla strony przedmiotu: ile plików z listy jest zapisanych */
self.addEventListener("message", function (e) {
  if (!e.data || e.data.type !== "status" || !e.ports[0]) return;
  var dir = e.data.dir;
  var want = PRECACHE.filter(function (u) { return !dir || u.indexOf(dir + "/") === 0; });
  caches.open(CACHE).then(function (c) {
    return Promise.all(want.map(function (u) { return c.match(u); }));
  }).then(function (rs) {
    e.ports[0].postMessage({ have: rs.filter(Boolean).length, total: want.length, version: VERSION });
  });
});
