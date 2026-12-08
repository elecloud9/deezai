/* Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
   DeezAI's service worker, for phones and tablets that installed DeezAI as an app.
   It caches nothing (every DeezAI page carries a per-run token, so a cached page would be stale). Its one job: when a
   link is shared into DeezAI and the DeezAI computer cannot be reached (away from home, computer asleep), it keeps the
   link on this phone in a queue. The Reading list sends the queue the next time it opens on home Wi-Fi. */
const DB = 'dz-share', STORE = 'queue', FILES = 'files';

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (u.origin !== location.origin) return;
  // the Share menu posts here (so it can carry a PDF); turn it into the ordinary share screen
  if (e.request.method === 'POST' && u.pathname === '/share-in') { e.respondWith(shareIn(e.request)); return; }
  if (e.request.mode !== 'navigate' || u.pathname !== '/share') return;
  e.respondWith(fetch(e.request).catch(() => queued(u)));
});

async function shareIn(req) {
  const f = await req.formData(), q = new URLSearchParams();
  for (const k of ['title', 'text', 'url']) if (f.get(k)) q.set(k, f.get(k));
  const file = f.getAll('file').find(x => x && x.size && (x.type === 'application/pdf' || /\.pdf$/i.test(x.name || '')));
  if (file) q.set('file', String(await put(FILES, {blob: file, name: file.name || 'manual.pdf', at: Date.now()})));
  return Response.redirect('/share?' + q.toString(), 303);
}

function open_() {
  return new Promise((ok, bad) => {
    const r = indexedDB.open(DB, 2);
    r.onupgradeneeded = () => { const db = r.result; if (!db.objectStoreNames.contains(STORE)) db.createObjectStore(STORE, {autoIncrement: true});
      if (!db.objectStoreNames.contains(FILES)) db.createObjectStore(FILES, {autoIncrement: true}); };
    r.onerror = () => bad(r.error); r.onsuccess = () => ok(r.result);
  });
}
async function put(store, item) {
  const db = await open_();
  return new Promise((ok, bad) => { const tx = db.transaction(store, 'readwrite'), rq = tx.objectStore(store).add(item); rq.onsuccess = () => ok(rq.result); tx.onerror = () => bad(tx.error); });
}

const queue = item => put(STORE, item);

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
