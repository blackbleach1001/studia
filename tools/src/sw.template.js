/* Studia — service worker (plik generowany: tools/build_offline.py z tools/src/sw.template.js).
   Przy instalacji zapisuje w urządzeniu wszystkie strony przedmiotów offline + assets,
   więc notatki działają w trybie samolotowym. Strony: najpierw sieć (świeża wersja),
   bez sieci — kopia z pamięci. Pliki: najpierw kopia, w tle odświeżenie. */
var VERSION = "__VERSION__";
var CACHE = "studia-" + VERSION;
var RUNTIME = "studia-runtime";
var PRECACHE = __PRECACHE__;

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
