/* Önce ağ, olmazsa son kaydedilen sürüm: çevrimdışıyken son haberler okunabilir. */
var DEPO = 'sade-haber-1';
var KABUK = ['./', 'stil.css', 'uygulama.js', 'manifest.webmanifest', 'ikon-192.png'];
self.addEventListener('install', function (e) { e.waitUntil(caches.open(DEPO).then(function (d) { return d.addAll(KABUK); }).then(function () { return self.skipWaiting(); })); });
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (a) { return Promise.all(a.filter(function (k) { return k.indexOf('sade-haber-') === 0 && k !== DEPO; }).map(function (k) { return caches.delete(k); })); }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (e) {
  var u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || /\.apk$|ham\.json$/.test(u.pathname)) return;
  var anahtar = u.origin + u.pathname;
  e.respondWith(fetch(e.request).then(function (r) {
    if (r.ok) { var k = r.clone(); e.waitUntil(caches.open(DEPO).then(function (d) { return d.put(anahtar, k); })); }
    return r;
  }).catch(function () {
    return caches.match(anahtar).then(function (r) {
      if (!r) return Response.error();
      var b = new Headers(r.headers); b.set('X-Yedek', '1');
      return new Response(r.body, { status: 200, headers: b });
    });
  }));
});
