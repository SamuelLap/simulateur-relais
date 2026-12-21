// Service worker : l'application fonctionne sans Internet.
// La page est d'abord demandée au réseau (pour recevoir les mises à jour), sinon la copie en cache est utilisée.
const CACHE = 'simrelais-v22';
const FILES = ['./', './index.html', './electronique.html', './breadboard.html', './manifest.webmanifest',
  './icons/icon-192.png', './icons/icon-512.png', './icons/icon-maskable-512.png',
  './icons/apple-touch-icon.png', './icons/favicon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== CACHE && k !== 'simrelais-prefs').map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  const fresh = req.mode === 'navigate' || req.url.endsWith('.html') || req.url.endsWith('/') || new URL(req.url).pathname.includes('/defis/');
  if (fresh) {
    // cache:'no-cache' : le navigateur revérifie toujours auprès du serveur (pages et défis du jour)
    e.respondWith(fetch(req, {cache: 'no-cache'}).then(res => {
      const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); return res;
    }).catch(() => caches.match(req).then(r => r || (req.mode === 'navigate' ? caches.match('./index.html') : Response.error()))));
    return;
  }
  e.respondWith(caches.match(req).then(r => r || fetch(req).then(res => {
    const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); return res;
  })));
});

/* ---------- Rappel du défi du jour (sans serveur) ----------
   L'app enregistre une synchronisation périodique. Quand l'appareil la déclenche (environ une fois
   par heure ou moins, selon l'appareil), on vérifie : rappel activé, heure choisie dépassée,
   défi du jour publié, pas encore fait, pas encore rappelé aujourd'hui. */
const NIV = ['', 'Facile', 'Intermédiaire', 'Avancé', 'Expert'];
const jour = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
async function lirePrefs() {
  try { const c = await caches.open('simrelais-prefs'); const r = await c.match('./__prefs__'); return r ? await r.json() : {}; } catch (_) { return {}; }
}
async function ecrirePrefs(p) {
  const c = await caches.open('simrelais-prefs');
  await c.put('./__prefs__', new Response(JSON.stringify(p), {headers: {'Content-Type': 'application/json'}}));
}
async function verifierDefi() {
  const p = await lirePrefs();
  if (!p.on) return;
  const now = new Date(), t = jour(now);
  if (p.last === t) return;
  const [h, m] = String(p.time || '17:00').split(':').map(Number);
  if (now.getHours() * 60 + now.getMinutes() < h * 60 + m) return;
  if (p.done && p.done['jour-' + t]) return;
  let idx;
  try { idx = await (await fetch('defis/index.json', {cache: 'no-cache'})).json(); } catch (_) { return; }
  const d = (idx.defis || []).find(x => x.date === t);
  if (!d) return;
  await self.registration.showNotification('🎯 Défi du jour', {
    body: (d.title || 'Un nouveau défi t\'attend') + ' · ' + (NIV[d.lvl] || 'Avancé'),
    icon: 'icons/icon-192.png', badge: 'icons/favicon.png', tag: 'defi-du-jour',
    data: {url: 'index.html?jour#defis'}
  });
  p.last = t; await ecrirePrefs(p);
}
self.addEventListener('periodicsync', e => { if (e.tag === 'defi-du-jour') e.waitUntil(verifierDefi()); });
self.addEventListener('message', e => { if (e.data === 'verifier-defi') e.waitUntil(verifierDefi()); });
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = new URL((e.notification.data && e.notification.data.url) || 'index.html#defis', self.registration.scope).href;
  e.waitUntil(clients.matchAll({type: 'window', includeUncontrolled: true}).then(ws => {
    for (const w of ws) if ('focus' in w) { if (w.navigate) w.navigate(url); return w.focus(); }
    return clients.openWindow(url);
  }));
});
