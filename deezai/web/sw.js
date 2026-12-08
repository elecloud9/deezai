/* Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
   DeezAI's service worker, for phones and tablets that installed DeezAI as an app.
   It caches nothing (every DeezAI page carries a per-run token, so a cached page would be stale). Its one job: when a
   link is shared into DeezAI and the DeezAI computer cannot be reached (away from home, computer asleep), it keeps the
   link on this phone in a queue. The Reading list sends the queue the next time it opens on home Wi-Fi. */
const DB = 'dz-share', STORE = 'queue';

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.mode !== 'navigate' || u.origin !== location.origin || u.pathname !== '/share') return;
  e.respondWith(fetch(e.request).catch(() => queued(u)));
});

function queue(item) {
  return new Promise((ok, bad) => {
    const r = indexedDB.open(DB, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(STORE, {autoIncrement: true});
    r.onerror = () => bad(r.error);
    r.onsuccess = () => { const tx = r.result.transaction(STORE, 'readwrite'); tx.objectStore(STORE).add(item); tx.oncomplete = () => ok(); tx.onerror = () => bad(tx.error); };
  });
}

async function queued(u) {
  const p = u.searchParams, item = {url: p.get('url') || '', title: p.get('title') || '', text: p.get('text') || '', at: Date.now()};
  let ok = true;
  try { await queue(item); } catch (err) { ok = false; }
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const what = esc(item.title || item.url || item.text).slice(0, 300);
  const body = `<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DeezAI · Saved on this phone</title><style>body{margin:0;font:16px/1.5 system-ui,sans-serif;background:#0F1719;color:#E6EEEE;display:grid;place-items:center;min-height:100vh}
main{max-width:420px;padding:24px}h1{font-size:22px;margin:0 0 8px}p{color:#C3D1D1}.w{word-break:break-word;color:#3FB4C2}</style></head>
<body><main><h1>${ok ? 'Saved on this phone' : 'Could not save'}</h1><p class="w">${what}</p>
<p>${ok ? 'DeezAI could not be reached just now (away from home, or the computer is asleep). It will be added to your Reading list the next time you open it on your home Wi-Fi.'
        : 'DeezAI could not be reached and this phone could not keep the link. Try again at home.'}</p></main></body></html>`;
  return new Response(body, {headers: {'Content-Type': 'text/html; charset=utf-8', 'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'"}});
}
