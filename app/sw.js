// Offline: cache the landing page (/) and the reader (/app) on install. Pages and verse data are network-first so a
// deploy shows on the next open; everything else is cache-first. Web fonts are cached the first time they load.
// Bump VERSION when files change.
const VERSION = 'gita-v52';
const FILES = ['./', 'app', 'fonts/fonts.css', 'tokens.css', 'base.css', 'data/gita.json', 'manifest.webmanifest', 'icon.svg', 'icon-192.png', 'icon-512.png', 'upi-qr.png'];
const FONT_HOSTS = /(^|\.)(fonts\.googleapis\.com|fonts\.gstatic\.com|fontshare\.com)$/;

// cache: 'reload' skips the browser's HTTP cache, so an update never re-saves an old stylesheet.
self.addEventListener('install', e => e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES.map(f => new Request(f, {cache: 'reload'})))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim())));

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;  // notes posted to /api/note go straight to the network
  const url = new URL(e.request.url);
  // Pages and everything under /data/ (verses, translation languages) are network-first and saved for offline.
  const fresh = e.request.mode === 'navigate' || (url.origin === location.origin && url.pathname.includes('/data/'));
  if (!fresh) return e.respondWith(caches.match(e.request, {ignoreSearch: true}).then(r => r || fetch(e.request).then(res => {
    if (FONT_HOSTS.test(url.hostname) && (res.ok || res.type === 'opaque')) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); }
    return res;
  })));
  // Each page is cached under its own path ("/" and "/app"), never one shared key.
  const key = url.pathname.replace(/\.html$/, '');
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok && !r.redirected) { const copy = r.clone(); caches.open(VERSION).then(c => c.put(key, copy)); }
    return r;
  }).catch(() => caches.match(key)));
});
