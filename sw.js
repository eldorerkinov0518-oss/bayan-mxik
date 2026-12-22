// Installed app (PWA): pages and files of this site are fetched fresh from the network and kept as a copy,
// so the app still opens without internet. Requests to other sites (database, exchange rates) are not touched.
// 22.12.2026: a page is kept under ONE key (its path, without ?v=… or #…). Before, every link with its own ?v= left its own
// 2.6 MB copy and, when the network failed for a moment, the OLDEST of them was shown (Alex saw v09.12 on 22.12).
const CACHE = 'bayan-v3';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png']).catch(() => {}))); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  // Asl Belgisi data and the tasnif proxy are never kept in the cache: an old answer must not pass for a fresh one.
  if (r.method !== 'GET' || u.origin !== location.origin || u.pathname.startsWith('/asl/') || u.pathname.startsWith('/api/')) return;
  const keep = (key, res) => { if (res.ok && !res.redirected) { const c = res.clone(); caches.open(CACHE).then(x => x.put(key, c)); } return res; };
  if (r.mode === 'navigate') {
    // A page: always asked from the server anew (the browser's own cache is only re-validated), the copy is for offline only.
    const key = u.origin + (u.pathname.endsWith('/') ? u.pathname + 'index.html' : u.pathname);
    e.respondWith(fetch(u.origin + u.pathname + u.search, { cache: 'no-cache', credentials: 'same-origin' }).then(res => res.redirected ? fetch(r) : keep(key, res))
      .catch(() => caches.match(key).then(m => m || caches.match('./index.html')).then(m => m || Response.error())));
    return;
  }
  e.respondWith(fetch(r).then(res => keep(r, res))
    .catch(() => caches.match(r, { ignoreSearch: true }).then(m => m || Response.error())));
});
