/* Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
   Shared on every DeezAI page: the run log (everything you start is kept in Outputs), live
   "checking" progress with time, screenshots, pop-out windows, the deep-dive background and
   the plum-to-mauve top buttons. Kept in this browser only (localStorage); nothing is sent. */
(function () {
  if (window.DZ) return;
  const DZ = window.DZ = {};
  const Q = new URLSearchParams(location.search), KEY = Q.get('k');
  const PAGE = location.pathname;
  const PAGES = {'/': 'Dashboard', '/security': 'Security lab', '/secmine': 'Security analytics', '/lab': 'Data lab', '/stats': 'Computer statistics',
    '/crypto': 'Cryptography & quantum', '/code': 'Code editors & agent managers', '/notes': 'Notepad & safe paste', '/router': 'Router, provider & VPN',
    '/ctf': 'CTF corner & cyber awareness', '/mini': 'Mini window', '/outputs': 'Outputs',
    '/feeds': 'Feeds & AI models', '/homelab': 'Software & VM guide', '/hardware': 'Hardware lab', '/credits': 'Credits, licences & references'};
  DZ.PAGES = PAGES;
  const MINI = PAGE === '/mini';
  const withK = u => KEY ? u + (u.includes('?') ? '&' : '?') + 'k=' + encodeURIComponent(KEY) : u;
  DZ.withK = withK;
  const mk = (tag, attrs, ...kids) => { const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) { if (v == null || v === false) continue; if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v); }
    for (const c of kids.flat()) if (c != null && c !== false) n.append(c.nodeType ? c : document.createTextNode(String(c))); return n; };
  DZ.mk = mk;

  /* ---------------- the run log ---------------- */
  const STORE = 'deezai-runs', DURS = 'deezai-durations', SECS = 'deezai-runs-sec', MAXRUNS = 150, MAXRES = 60000;
  // never kept: polling, passcodes, vault, keys, notes and chats
  const SKIP = /^\/api\/(token|state|progress|net-progress|sec\/(status|set|unlock|lock|data)|vault\/|brain$|brain-save|brain-test|notes|chats|chat-|place-|abacus|usage|meter$|hub$|tracker$|report-count|report-options|data-groups|editors|stats$|servers$|cloud$|feeds$|feeds-settings|guide\/|rules$|rsa\/keys)/;
  const SECURE = /^\/api\/(sec\/|secmine\/|ctf\/)/;          // results stay in this tab only, like the Security lab passcode
  const CATS = [[/^\/api\/spot/, 'Spot checks'], [/^\/api\/check$/, 'Full checks'], [/^\/api\/datalab\//, 'Data lab'], [/^\/api\/secmine\//, 'Security analytics'],
    [/^\/api\/(scan-network|scan-nearby|ports|router|isp|unifi|vpn|containers)/, 'Network'], [/^\/api\/ctf\//, 'CTF corner'], [/^\/api\/sec\/cve/, 'Security lab'],
    [/^\/api\/(ask|brain-pull|brain-backup)/, 'Helper'], [/^\/api\/(airplane|online|notice|family|practice|meter-toggle|budget)/, 'Settings']];
  DZ.CATS = ['Spot checks', 'Full checks', 'Data lab', 'Security analytics', 'Security lab', 'Network', 'CTF corner', 'Checks', 'Helper', 'Settings', 'Screenshots'];
  const cat = p => (CATS.find(([re]) => re.test(p)) || [0, 'Checks'])[1];
  const ls = {get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }};
  const ss = {get(k, d) { try { const v = JSON.parse(sessionStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }};
  DZ.runs = () => ls.get(STORE, []);
  DZ.secResult = id => ss.get(SECS, {})[id];
  function save(runs) {
    runs = runs.slice(-MAXRUNS);
    while (!ls.set(STORE, runs) && runs.length) {                 // full: drop the biggest old results first, then old runs
      const big = runs.findIndex(r => r.result != null || r.thumb);
      if (big >= 0 && big < runs.length - 1) { delete runs[big].result; delete runs[big].thumb; runs[big].dropped = true; } else runs.shift();
    }
    DZ.onchange && DZ.onchange();
  }
  function upsert(run) { const runs = DZ.runs(); const i = runs.findIndex(r => r.id === run.id); if (i >= 0) runs[i] = run; else runs.push(run); save(runs); }
  DZ.upsert = upsert;
  DZ.remove = id => { save(DZ.runs().filter(r => r.id !== id)); };
  DZ.clear = () => { save(DZ.runs().filter(r => r.status === 'running')); };
  // the Activity list: finished items stay until read, then clear from the list (they stay saved in Outputs)
  DZ.patchMany = (ids, ch) => { const set = new Set(ids); const runs = DZ.runs(); let n = 0; runs.forEach(r => { if (set.has(r.id)) { Object.assign(r, ch); n++; } }); if (n) save(runs); };
  DZ.seen = ids => DZ.patchMany(ids.filter(Boolean), {seen: Date.now()});
  DZ.unseen = () => DZ.runs().filter(r => !r.seen && r.status !== 'running');
  function estimate(path) { const d = ls.get(DURS, {})[path]; if (!d || !d.length) return null; const s = [...d].sort((a, b) => a - b); return s[Math.floor(s.length / 2)]; }
  function learn(path, ms) { const all = ls.get(DURS, {}); all[path] = [...(all[path] || []), ms].slice(-7); ls.set(DURS, all); }
  DZ.estimate = estimate;

  let act = {t: -1e9, label: '', section: ''};
  const clean = s => (s || '').replace(/\s+/g, ' ').trim().slice(0, 80);
  function labelOf(n) { if (!n) return ''; return clean(n.getAttribute && (n.getAttribute('aria-label') || n.getAttribute('title')) || n.innerText || n.value || n.textContent); }
  const headText = s => { const h = s && s.querySelector('h2,h1'); if (!h) return ''; const c = h.cloneNode(true); c.querySelectorAll('.aichip,.dz-pop,small').forEach(x => x.remove()); return clean(c.textContent); };
  DZ.headText = headText;
  function sectionOf(n) { const s = n && n.closest && n.closest('section,.card,dialog,[aria-label]'); if (!s) return '';
    const h = s.querySelector('h2,h1,b'); return clean(h ? h.textContent : s.getAttribute('aria-label')); }
  function noteAct(n, label) { act = {t: performance.now(), label: label || labelOf(n), section: sectionOf(n)}; }
  addEventListener('click', e => { const n = e.target.closest && e.target.closest('button,a,[role=button],[role=radio],[role=option],summary,label,.set,.tile'); if (n) noteAct(n); }, true);
  addEventListener('submit', e => { const b = e.submitter || e.target.querySelector('button'); noteAct(b || e.target); }, true);
  addEventListener('change', e => noteAct(e.target, 'Changed ' + clean((e.target.labels && e.target.labels[0] && e.target.labels[0].textContent) || e.target.id)), true);
  addEventListener('keydown', e => { if (e.altKey && e.shiftKey) noteAct(document.activeElement, 'Keyboard shortcut Alt+Shift+' + (e.code || '').replace('Key', ''));
    else if (e.key === 'Enter') noteAct(document.activeElement); }, true);

  function summarise(path, d) {
    if (d == null) return '';
    if (typeof d !== 'object') return clean(String(d)).slice(0, 200);
    for (const k of ['summary', 'error', 'message', 'verdict', 'note', 'answer', 'reply']) if (typeof d[k] === 'string' && d[k]) return d[k].slice(0, 300);
    if (d.model && path.includes('datalab')) {
      const m = {kmeans: 'k-means groups', linear: 'linear regression', tree: 'decision tree', knn: 'nearest neighbours', outliers: 'unusual rows', compare: 'model comparison'}[d.model] || d.model;
      const bits = [m];
      if (d.silhouette != null) bits.push('silhouette ' + d.silhouette);
      if (d.accuracy != null) bits.push(Math.round(d.accuracy * 1000) / 10 + '% right on test rows');
      if (d.test && d.test.r2 != null) bits.push('R² ' + d.test.r2);
      if (d.flagged != null) bits.push(d.flagged + ' rows far from normal');
      if (d.best) bits.push('best: ' + d.best);
      if (d.rows_used) bits.push(d.rows_used + ' rows');
      return bits.join(' · ');
    }
    if (Array.isArray(d)) return d.length + ' item' + (d.length === 1 ? '' : 's');
    const arr = Object.entries(d).filter(([, v]) => Array.isArray(v));
    if (arr.length) return arr.slice(0, 3).map(([k, v]) => `${v.length} ${k.replace(/_/g, ' ')}`).join(' · ');
    if (d.ok === true) return 'Done';
    return Object.keys(d).slice(0, 5).join(', ');
  }
  const ofetch = window.fetch.bind(window);
  // signed out (timed out after 2 idle hours, or DeezAI restarted): back to the sign-in page, then here again
  let leaving = false;
  function signedOut(res) { if (res.status === 401 && !leaving && PAGE !== '/signin') { leaving = true;
      location.href = '/signin?next=' + encodeURIComponent(location.pathname + location.search) + (KEY ? '&k=' + encodeURIComponent(KEY) : ''); }
    return res; }
  // every open window locks: at once when you sign out in any of them, and within 20 s after a timeout or restart
  function lockNow() { if (leaving || PAGE === '/signin') return; leaving = true;
    try { document.documentElement.style.visibility = 'hidden'; } catch (e) {}
    location.replace('/signin?next=' + encodeURIComponent(location.pathname + location.search) + (KEY ? '&k=' + encodeURIComponent(KEY) : '')); }
  DZ.lockNow = lockNow;
  let bc = null; try { bc = new BroadcastChannel('deezai-signin'); bc.onmessage = e => { if (e.data === 'out') lockNow(); }; } catch (e) {}
  addEventListener('storage', e => { if (e.key === 'deezai-signout') lockNow(); });
  function check() { ofetch('/signin/check' + (KEY ? '?k=' + encodeURIComponent(KEY) : ''), {credentials: 'same-origin', cache: 'no-store'})
    .then(r => r.ok ? r.json() : {ok: r.status !== 403 ? false : true}).then(d => { if (d && d.ok === false) lockNow(); }).catch(() => {}); }
  setInterval(check, 20000);
  addEventListener('focus', check); document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') check(); });
  DZ.signOut = async () => {
    try { bc && bc.postMessage('out'); localStorage.setItem('deezai-signout', String(Date.now())); sessionStorage.removeItem('deezai-sec'); } catch (e) {} await ofetch('/signin/api' + (KEY ? '?k=' + encodeURIComponent(KEY) : ''), {method: 'POST', headers: Object.assign({'Content-Type': 'application/json'}, KEY ? {'X-Key': KEY} : {}), body: '{"action":"logout"}'});
    location.href = '/signin' + (KEY ? '?k=' + encodeURIComponent(KEY) : ''); };
  let seq = 0;
  window.fetch = function (input, init) {
    let path = '';
    try { path = new URL(typeof input === 'string' ? input : input.url, location.href).pathname; } catch (e) {}
    const user = performance.now() - act.t < 2500;
    if (!path.startsWith('/api/')) return ofetch(input, init);
    if (SKIP.test(path) || !user) return ofetch(input, init).then(signedOut);
    const method = ((init && init.method) || (input && input.method) || 'GET').toUpperCase();
    const run = {id: Date.now().toString(36) + '-' + (++seq), cat: cat(path), label: act.label || path, section: act.section, page: PAGE, path, method,
      t0: Date.now(), status: 'running', est: estimate(path), sec: SECURE.test(path)};
    upsert(run); live();
    const t = performance.now();
    return ofetch(input, init).then(signedOut).then(res => {
      const ms = Math.round(performance.now() - t); const ct = res.headers.get('content-type') || '';
      const done = data => { Object.assign(run, {ms, status: !res.ok ? 'error' : data && (data.away || (data.ok === false && data.error)) ? 'blocked' : data && data.error ? 'error' : 'ok'});
        run.summary = !res.ok ? `${res.status} ${res.statusText}` : summarise(path, data);
        if (data != null && typeof data === 'object') { const txt = JSON.stringify(data);
          if (run.sec) { const all = ss.get(SECS, {}); all[run.id] = txt.length <= MAXRES * 4 ? data : {note: 'Too large to keep.'}; ss.set(SECS, all); }
          else if (txt.length <= MAXRES) run.result = data; else run.big = Math.round(txt.length / 1024) + ' KB'; }
        if (res.ok) learn(path, ms); upsert(run); live(); };
      if (/json/.test(ct)) res.clone().json().then(done, () => done(null));
      else { const n = +res.headers.get('content-length') || 0; done(null); run.summary = ct.includes('html') || ct.includes('text') ? run.summary : 'File downloaded' + (n ? ` (${Math.round(n / 1024)} KB)` : ''); upsert(run); }
      return res;
    }, err => { Object.assign(run, {ms: Math.round(performance.now() - t), status: 'error', summary: 'DeezAI did not answer. Is it still running?'}); upsert(run); live(); throw err; });
  };
  // a run left "running" by a closed page is finished as unknown after 10 minutes
  (function tidy() { const runs = DZ.runs(); let ch = false; runs.forEach(r => { if (r.status === 'running' && Date.now() - r.t0 > 600000) { r.status = 'error'; r.summary = 'The page closed before it finished.'; ch = true; } }); if (ch) save(runs); })();

  /* ---------------- live "checking…" with time ---------------- */
  const BUSY = /\b(checking|looking|working|scanning|searching|running|testing|downloading|fetching|loading|starting|training)(…|\.\.\.)/i;
  const fmtS = ms => ms < 10000 ? (ms / 1000).toFixed(1) + ' s' : ms < 120000 ? Math.round(ms / 1000) + ' s' : Math.floor(ms / 60000) + ' min ' + Math.round(ms / 1000 % 60) + ' s';
  DZ.fmtS = fmtS;
  function ownText(n) { let s = ''; n.childNodes.forEach(c => { if (c.nodeType === 3) s += c.textContent; }); return s; }
  function mark(n) {
    if (!n || n.nodeType !== 1 || /^(SCRIPT|STYLE|OPTION|SELECT|TEXTAREA|INPUT|svg|text)$/.test(n.tagName) || n.closest('#dzDock,#dzLive')) return;
    const t = ownText(n);
    if (t.length < 160 && BUSY.test(t)) { if (!n.classList.contains('dz-checking')) { n.classList.add('dz-checking'); n.dataset.dzT0 = Date.now(); } }
    else if (n.classList.contains('dz-checking')) { n.classList.remove('dz-checking'); delete n.dataset.dzT0; n.removeAttribute('data-dz-el'); }
  }
  function scan(root) { if (root.nodeType !== 1) return; mark(root); root.querySelectorAll('*').forEach(mark); }
  const mo = new MutationObserver(ms => ms.forEach(m => { if (m.type === 'characterData') mark(m.target.parentElement);
    else { mark(m.target); m.addedNodes.forEach(scan); } }));
  function newestRunning() { return DZ.runs().filter(r => r.status === 'running' && Date.now() - r.t0 < 600000).sort((a, b) => b.t0 - a.t0)[0]; }
  setInterval(() => {
    const r = newestRunning();
    document.querySelectorAll('.dz-checking').forEach(n => { if (!n.isConnected) return; const el = Date.now() - (+n.dataset.dzT0 || Date.now());
      const left = r && r.est ? Math.max(0, r.est - (Date.now() - r.t0)) : null;
      n.setAttribute('data-dz-el', fmtS(el) + (left != null ? (left > 500 ? ' · about ' + fmtS(left) + ' left' : ' · nearly done') : '')); });
  }, 250);

  /* ---------------- the activity menu (live) ---------------- */
  let dock, liveBox, openList = false, shown = [];
  function bar(r) {
    const el = Date.now() - r.t0;
    if (r.status !== 'running') return mk('div', {class: 'dz-bar ' + r.status}, mk('i', {style: 'width:100%'}));
    if (r.est) return mk('div', {class: 'dz-bar'}, mk('i', {style: `width:${Math.min(96, el / r.est * 100).toFixed(1)}%`}));
    return mk('div', {class: 'dz-bar ind'}, mk('i'));
  }
  function line(r) {
    const el = r.status === 'running' ? Date.now() - r.t0 : r.ms;
    const st = {running: 'Checking…', ok: '✓ Done', error: '✕ Did not work', blocked: '✈ Switched off'}[r.status] || r.status;
    const left = r.status === 'running' && r.est ? Math.max(0, r.est - el) : null;
    const done = r.status !== 'running';
    return mk('div', {class: 'dz-run ' + r.status, role: 'button', tabindex: '0', title: 'Open in Outputs', onclick: e => { if (e.target.closest('.dz-gotit')) return; if (done) DZ.seen([r.id]); DZ.openOutputs(r.id); live(); },
      onkeydown: e => { if (e.key === 'Enter') e.currentTarget.click(); }},
      done ? mk('button', {type: 'button', class: 'dz-gotit', title: 'Read: clear it from this list (it stays in Outputs)', 'aria-label': 'Mark ' + r.label + ' as read', onclick: () => { DZ.seen([r.id]); live(); }}, '✓') : null,
      mk('span', {class: 'dz-top'}, mk('b', {}, r.label), mk('span', {class: 'dz-st'}, st)),
      mk('span', {class: 'dz-meta'}, `${r.cat} · ${PAGES[r.page] || r.page} · ${fmtS(el || 0)}` + (left != null ? (left > 500 ? ` · about ${fmtS(left)} left` : ' · nearly done') : r.status === 'running' ? ' · first time, no estimate yet' : '')),
      bar(r), r.status !== 'running' && r.summary ? mk('span', {class: 'dz-sum'}, r.summary) : null);
  }
  function live() {
    if (MINI || !dock) return;
    const runs = DZ.runs(), running = runs.filter(r => r.status === 'running' && Date.now() - r.t0 < 600000);
    const fresh = DZ.unseen();
    $c('dzCount').textContent = running.length ? running.length + ' running' : fresh.length ? fresh.length + ' new' : '';
    $c('dzCount').className = running.length ? 'dz-count busy' : 'dz-count';
    // running, then finished but not read yet; read ones clear from here and stay in Outputs
    const show = [...running.slice(-4).reverse(), ...fresh.slice(openList ? -12 : -3).reverse()];
    shown = show.filter(r => r.status !== 'running').map(r => r.id);
    liveBox.hidden = !show.length && !openList;
    liveBox.replaceChildren(...[
      openList ? mk('div', {class: 'dz-head'}, mk('b', {}, 'Activity'), mk('span', {}, 'What is running, and finished results you have not read yet. Once read they clear from here; everything stays saved in Outputs.')) : null,
      ...show.map(line),
      openList && !show.length ? mk('p', {class: 'dz-empty'}, runs.length ? 'All read. Earlier results are saved in Outputs.' : 'Nothing run yet. Press a check, a scan or Run, and it appears here with a live timer.') : null,
      fresh.length > 1 ? mk('button', {type: 'button', class: 'dz-allread', onclick: () => { DZ.seen(fresh.map(r => r.id)); live(); }}, `✓ Mark all ${fresh.length} as read`) : null,
      openList ? mk('div', {class: 'dz-foot'}, mk('button', {type: 'button', onclick: () => DZ.openOutputs()}, 'Open Outputs ↗'), mk('button', {type: 'button', onclick: () => DZ.snap()}, '📷 Screenshot')) : null].filter(Boolean));
  }
  const $c = id => document.getElementById(id);
  DZ.openOutputs = id => { const w = window.open(withK('/outputs') + (id ? '#' + id : ''), 'deezai-outputs', 'popup,width=1180,height=820'); if (w) w.focus(); };
  function buildDock() {
    if (MINI || PAGE === '/outputs') return;
    dock = mk('div', {id: 'dzDock', role: 'region', 'aria-label': 'Activity and screenshots'},
      mk('button', {type: 'button', id: 'dzAct', 'aria-expanded': 'false', title: 'Activity: everything you started, with live progress (Alt+Shift+O opens Outputs)',
        onclick: () => { if (openList) DZ.seen(shown); openList = !openList; $c('dzAct').setAttribute('aria-expanded', String(openList)); live(); }}, '⚡ Activity ', mk('span', {id: 'dzCount', class: 'dz-count'})),
      mk('button', {type: 'button', title: 'Outputs window: every result you ran, with a side menu', onclick: () => DZ.openOutputs()}, 'Outputs ↗'),
      mk('button', {type: 'button', title: 'Screenshot of this page or another window (Alt+Shift+P)', 'aria-label': 'Take a screenshot', onclick: () => DZ.snap()}, '📷'),
      mk('button', {type: 'button', title: 'Sign out of DeezAI in this browser', 'aria-label': 'Sign out', onclick: () => DZ.signOut()}, '⏻'));
    liveBox = mk('div', {id: 'dzLive', 'aria-live': 'polite', hidden: ''});
    document.body.append(liveBox, dock);
    live(); setInterval(() => { if (!liveBox.hidden) live(); else if (DZ.runs().some(r => r.status === 'running')) live(); }, 250);
    addEventListener('storage', e => { if (e.key === STORE) live(); });
  }
  addEventListener('keydown', e => { if (!e.altKey || !e.shiftKey) return;
    if (e.code === 'KeyP') { e.preventDefault(); DZ.snap(); } else if (e.code === 'KeyO') { e.preventDefault(); DZ.openOutputs(); } });

  /* ---------------- toasts ---------------- */
  DZ.toast = (msg, kids) => { let t = $c('dzToast'); if (!t) { t = mk('div', {id: 'dzToast', role: 'status'}); document.body.append(t); }
    t.replaceChildren(mk('span', {}, msg), ...(kids || [])); t.hidden = false; clearTimeout(DZ.toast.t); DZ.toast.t = setTimeout(() => { t.hidden = true; }, 7000); };

  /* ---------------- screenshots ---------------- */
  const stamp = () => { const d = new Date(), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}-${p(d.getMinutes())}-${p(d.getSeconds())}`; };
  DZ.snap = async function (target, title) {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) {
      DZ.toast(isSecureContext ? 'This browser cannot take screenshots. Use Windows key + Shift + S (Windows) or Print Screen.' :
        'Screenshots work when DeezAI is opened on its own computer (localhost). On a tablet, use the tablet\'s own screenshot buttons.'); return; }
    if (target) target.scrollIntoView({block: 'start'});
    let stream;
    try { stream = await navigator.mediaDevices.getDisplayMedia({video: {displaySurface: 'browser', frameRate: 5}, audio: false, preferCurrentTab: true, selfBrowserSurface: 'include', surfaceSwitching: 'exclude'}); }
    catch (e) { DZ.toast('Screenshot cancelled.'); return; }
    const hide = [dock, liveBox, $c('dzToast')].filter(Boolean); hide.forEach(n => n.style.visibility = 'hidden');
    try {
      const track = stream.getVideoTracks()[0], v = mk('video'); v.muted = true; v.srcObject = stream; await v.play();
      await new Promise(r => setTimeout(r, 450));                     // let the browser's share prompt fade first
      let sx = 0, sy = 0, sw = v.videoWidth, sh = v.videoHeight, part = false;
      if (target && (track.getSettings().displaySurface === 'browser')) {
        const r = target.getBoundingClientRect(), k = v.videoWidth / innerWidth;
        sx = Math.max(0, r.left * k); sy = Math.max(0, r.top * k); sw = Math.min(v.videoWidth - sx, r.width * k); sh = Math.min(v.videoHeight - sy, r.height * k); part = r.bottom > innerHeight;
      }
      const c = mk('canvas'); c.width = Math.round(sw); c.height = Math.round(sh); c.getContext('2d').drawImage(v, sx, sy, sw, sh, 0, 0, c.width, c.height);
      track.stop(); stream.getTracks().forEach(t => t.stop());
      const blob = await new Promise(r => c.toBlob(r, 'image/png'));
      const name = `DeezAI ${clean(title || PAGES[PAGE] || 'screen').replace(/[^\w .-]/g, '')} ${stamp()}.png`;
      const a = mk('a', {href: URL.createObjectURL(blob), download: name}); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000);
      let copied = false; try { await navigator.clipboard.write([new ClipboardItem({'image/png': blob})]); copied = true; } catch (e) {}
      const tc = mk('canvas'), tw = Math.min(360, c.width); tc.width = tw; tc.height = Math.round(c.height * tw / c.width); tc.getContext('2d').drawImage(c, 0, 0, tc.width, tc.height);
      upsert({id: Date.now().toString(36) + '-s' + (++seq), cat: 'Screenshots', label: title ? 'Screenshot: ' + title : 'Screenshot of ' + (track.getSettings().displaySurface === 'browser' ? PAGES[PAGE] || 'this page' : 'a window or screen'),
        page: PAGE, path: '', t0: Date.now(), ms: 0, status: 'ok', summary: `${name} · ${c.width}×${c.height}` + (copied ? ' · also copied' : ''), thumb: tc.toDataURL('image/jpeg', .72), file: name});
      DZ.toast(`Saved ${name} to your Downloads` + (copied ? ' and copied it, ready to paste.' : '.') + (part ? ' Only the part on screen was captured.' : ''));
      live();
    } finally { hide.forEach(n => n.style.visibility = ''); }
  };

  /* ---------------- pop-out windows (any section) and the one-section window ---------------- */
  DZ.popOut = (id, title) => { const u = new URL(location.href); u.searchParams.delete('win'); u.searchParams.delete('only'); u.searchParams.set(PAGE === '/' ? 'only' : 'win', id); u.hash = '';
    const w = window.open(u.pathname + u.search, 'deezai-' + PAGE.replace(/\W/g, '') + '-' + id, 'popup,width=1040,height=800'); if (w) w.focus(); };
  // "only in its own window": the section folds to a slim stub here, which tidies the page; remembered per page
  const MOVED = 'deezai-moved';
  const moved = () => ls.get(MOVED, {})[PAGE] || [];
  function setMoved(id, on) { const all = ls.get(MOVED, {}); const l = new Set(all[PAGE] || []); on ? l.add(id) : l.delete(id); all[PAGE] = [...l]; ls.set(MOVED, all); applyMoved(); }
  DZ.moveOut = (id, title) => { setMoved(id, true); DZ.popOut(id, title); };
  function applyMoved() {
    if (MINI || Q.get('win') || Q.get('only') || PAGE === '/outputs') return;
    const m = new Set(moved());
    document.querySelectorAll('.dz-moved').forEach(s => { if (!m.has(s.id)) { s.classList.remove('dz-moved'); s.querySelector(':scope > .dz-stub') && s.querySelector(':scope > .dz-stub').remove(); } });
    m.forEach(id => { const s = document.getElementById(id); if (!s || s.classList.contains('dz-moved')) return;
      const t = headText(s) || id;
      s.classList.add('dz-moved');
      s.prepend(mk('div', {class: 'dz-stub'}, mk('span', {}, mk('b', {}, t), ' is shown only in its own window.'),
        mk('button', {type: 'button', onclick: () => DZ.popOut(id, t)}, '⧉ Open the window'), mk('button', {type: 'button', onclick: () => setMoved(id, false)}, 'Bring back here')));
    });
  }
  addEventListener('storage', e => { if (e.key === MOVED) applyMoved(); });
  function popButtons() {
    if (MINI || PAGE === '/outputs' || Q.get('win')) return;
    const secs = [...document.querySelectorAll('section[id], .card[id]')].filter(s => !s.parentElement.closest('section[id], .card[id]') && !s.closest('dialog') && s.id !== 'lock');
    secs.forEach(s => {
      if (s.querySelector(':scope > .dz-pop')) return;
      const t = headText(s) || s.id;
      const box = mk('div', {class: 'dz-pop'});
      if (!(PAGE === '/' && s.querySelector('.popout'))) box.append(mk('button', {type: 'button', title: 'Open in its own window', 'aria-label': 'Open ' + t + ' in its own window', onclick: () => DZ.popOut(s.id, t)}, '⧉'));
      box.append(mk('button', {type: 'button', title: 'Show only in its own window (folds away here to tidy the page)', 'aria-label': 'Move ' + t + ' to its own window', onclick: () => DZ.moveOut(s.id, t)}, '⇱'));
      box.append(mk('button', {type: 'button', title: 'Screenshot of this section', 'aria-label': 'Screenshot of ' + t, onclick: () => DZ.snap(s, t)}, '📷'));
      s.classList.add('dz-pophost'); s.prepend(box);
    });
  }
  DZ.refreshPops = popButtons;
  function winMode() {
    const id = Q.get('win') || (PAGE === '/' && Q.get('only')); if (!id) return;
    const tgt = document.getElementById(id); if (!tgt) return;
    document.body.classList.add('dz-win');
    if (PAGE !== '/') for (let n = tgt; n && n !== document.body; n = n.parentElement) {
      [...n.parentElement.children].forEach(sib => { if (sib !== n && !/^(SCRIPT|STYLE|DIALOG)$/.test(sib.tagName) && !['lock', 'dzDock', 'dzLive', 'dzToast', 'dzWinBar'].includes(sib.id) && !sib.classList.contains('lock')) sib.setAttribute('data-dz-hide', ''); });
    }
    tgt.removeAttribute('hidden');
    const t = headText(tgt) || id;
    document.title = t + ' · DeezAI';
    const barEl = mk('div', {id: 'dzWinBar'}, mk('span', {}, mk('small', {}, PAGES[PAGE] || ''), mk('b', {}, t)),
      mk('button', {type: 'button', onclick: async () => { try { await navigator.clipboard.writeText(tgt.innerText); DZ.toast('Copied the text of this window.'); } catch (e) { DZ.toast('Select the text and press Ctrl+C.'); } }}, 'Copy text'),
      mk('button', {type: 'button', onclick: () => DZ.snap(tgt, t)}, '📷 Screenshot'),
      mk('label', {class: 'dz-only'}, mk('input', {type: 'checkbox', ...(moved().includes(id) ? {checked: ''} : {}), onchange: e => setMoved(id, e.target.checked)}), 'Only in this window (tidy the main page)'),
      mk('a', {href: withK(PAGE) + '#' + id, target: '_blank', rel: 'opener'}, 'Open the whole page ↗'));
    document.body.prepend(barEl);
  }

  /* ---------------- long sections fold to a few lines, with Show all ---------------- */
  // Anything taller than about 15 lines starts folded (title plus about 3 lines). Opening it is remembered
  // per page; a section opened in its own window is always shown in full.
  const OPENED = 'deezai-unfolded', FOLD_AT = 340;
  const opened = () => ls.get(OPENED, {})[PAGE] || [];
  function setOpened(id, on) { const all = ls.get(OPENED, {}); const l = new Set(all[PAGE] || []); on ? l.add(id) : l.delete(id); all[PAGE] = [...l]; ls.set(OPENED, all); }
  function foldCheck(s) {
    if (s.classList.contains('dz-moved') || s.hidden || s.offsetParent === null) return;
    const isOpen = opened().includes(s.id), folded = s.classList.contains('dz-folded');
    // the content's own height, not the box (a short card in a row of tall ones is stretched, not long)
    let full = 0; for (const c of s.children) { if (c.classList.contains('dz-fold') || c.classList.contains('dz-pop') || c.offsetParent === null) continue; full = Math.max(full, c.offsetTop + c.offsetHeight); }
    full += 20;
    let btn = s.querySelector(':scope > .dz-fold');
    if (full < FOLD_AT) { if (btn) btn.remove(); s.classList.remove('dz-folded', 'dz-foldable'); return; }
    s.classList.add('dz-foldable');
    if (!btn) { btn = mk('button', {type: 'button', class: 'dz-fold', 'aria-controls': s.id, onclick: () => { const f = !s.classList.contains('dz-folded'); s.classList.toggle('dz-folded', f); setOpened(s.id, !f); label(); if (f) s.scrollIntoView({block: 'nearest'}); }});
      s.append(btn); if (!isOpen) s.classList.add('dz-folded'); }
    const label = () => { const f = s.classList.contains('dz-folded'), lines = Math.round((s.scrollHeight - 150) / 22);
      btn.textContent = f ? `Show all ▾  (about ${Math.max(5, lines)} more lines)` : 'Fold it away ▴'; btn.setAttribute('aria-expanded', String(!f)); };
    label();
  }
  function folds() {
    if (MINI || PAGE === '/outputs' || Q.get('win') || Q.get('only')) return;
    const secs = [...document.querySelectorAll('section[id], .card[id]')].filter(s => !s.parentElement.closest('section[id], .card[id]') && !s.closest('dialog') && s.id !== 'lock' && !s.hasAttribute('data-dz-nofold'));
    const ro = new ResizeObserver(es => es.forEach(e => foldCheck(e.target)));
    secs.forEach(s => { ro.observe(s); foldCheck(s);
      s.addEventListener('focusin', e => { if (s.classList.contains('dz-folded') && !e.target.classList.contains('dz-fold') && !e.target.closest('.dz-pop')) { s.classList.remove('dz-folded'); foldCheck(s); } }); });
    addEventListener('hashchange', () => { const t = document.getElementById(location.hash.slice(1)); const s = t && t.closest('.dz-folded'); if (s) { s.classList.remove('dz-folded'); foldCheck(s); } });
    const h = location.hash && document.getElementById(location.hash.slice(1)); const hs = h && h.closest('.dz-folded'); if (hs) hs.classList.remove('dz-folded');
  }

  /* ---------------- deep-dive background: darker the further down you go ---------------- */
  function rgb(c) { const m = (c || '').match(/[\d.]+/g); return m ? m.slice(0, 3).map(Number) : null; }
  function deep() {
    document.documentElement.style.removeProperty('--dz-deep0'); document.body.classList.remove('dz-deep');
    const bg = rgb(getComputedStyle(document.body).backgroundColor); if (!bg) return;
    const lum = (0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]) / 255, dark = lum < 0.4;
    const to = dark ? bg.map((v, i) => Math.round(v * 0.42 + [2, 4, 8][i] * 0.58)) : bg.map((v, i) => Math.round(v * 0.74 + [28, 74, 96][i] * 0.26));
    document.documentElement.style.setProperty('--dz-deep0', `rgb(${bg.join(',')})`);
    document.documentElement.style.setProperty('--dz-deep1', `rgb(${to.join(',')})`);
    document.body.classList.add('dz-deep'); document.body.classList.toggle('dz-dark', dark);
  }

  /* ---------------- plum to mauve: the top buttons ---------------- */
  const SPECTRUM = ['#5E1F4F', '#74305F', '#8A4471', '#A05C86', '#B5779C', '#C696B4', '#D4B0C8'];
  function spectrum() {
    const btns = [...document.querySelectorAll('header .btn, header a.btn, #dzSpec .btn')].filter(b => !b.classList.contains('p') && !b.classList.contains('homebtn') && !b.closest('.searchbtn') && !b.closest('dialog'));
    btns.forEach((b, i) => { const c = SPECTRUM[Math.min(i, SPECTRUM.length - 1)]; b.classList.add('dz-plum'); b.style.setProperty('--dz-c', c); b.style.setProperty('--dz-ink', i >= 4 ? '#3A1230' : '#fff'); });
  }

  /* ---------------- golden-ratio launcher: a draggable rotary dial on every page ----------------
     The icon is drawn from the golden ratio itself: Fibonacci squares (1,1,2,3,5,8,13) tile a golden
     rectangle and quarter-circle arcs through them form the spiral. Click (or Enter/Space) opens a
     rotary menu of DeezAI's pages fanned towards the middle of the screen; drag it anywhere (or
     Shift+arrow keys); Home puts it back. Position is kept in this browser only. */
  const PHI = (1 + Math.sqrt(5)) / 2;
  DZ.LAUNCH = [['/', 'Dashboard', '⌂'], ['/feeds', 'Feeds & AI models', '◉'], ['/homelab', 'Software & VMs', '▣'], ['/hardware', 'Hardware lab', '⚙'],
    ['/crypto', 'Cryptography', '⚿'], ['/ctf', 'CTF corner', '⚑'], ['/security', 'Security lab', '⛨'], ['/credits', 'Credits & licences', '©']];
  function spiralSvg(size) {
    const ns = 'http://www.w3.org/2000/svg', s = document.createElementNS(ns, 'svg'), fib = [1, 1, 2, 3, 5, 8, 13];
    const W = 21, H = 13;                                    // 21 x 13: a Fibonacci (golden) rectangle
    s.setAttribute('viewBox', '-2 -6 25 25'); s.setAttribute('width', size); s.setAttribute('height', size); s.setAttribute('aria-hidden', 'true');
    const add = (tag, a) => { const n = document.createElementNS(ns, tag); for (const k in a) n.setAttribute(k, a[k]); s.append(n); return n; };
    add('circle', {cx: 10.5, cy: 6.5, r: 12, class: 'dzphi-face'});
    for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6, r1 = 10.9, r2 = i % 3 ? 11.5 : 11.9;
      add('line', {x1: 10.5 + r1 * Math.cos(a), y1: 6.5 + r1 * Math.sin(a), x2: 10.5 + r2 * Math.cos(a), y2: 6.5 + r2 * Math.sin(a), class: 'dzphi-tick'}); }
    // lay the squares out anticlockwise, largest first, and draw one quarter arc in each
    let x = 0, y = 0, w = W, h = H, d = '';
    for (let i = fib.length - 1, k = 0; i >= 0; i--, k++) {
      const f = fib[i], dir = k % 4; let sx, sy, cx, cy, a0;
      if (dir === 0) { sx = x; sy = y; x += f; w -= f; cx = sx + f; cy = sy + f; a0 = Math.PI; }
      else if (dir === 1) { sx = x; sy = y; y += f; h -= f; cx = sx; cy = sy + f; a0 = -Math.PI / 2; }
      else if (dir === 2) { sx = x + w - f; sy = y; w -= f; cx = sx; cy = sy; a0 = 0; }
      else { sx = x; sy = y + h - f; h -= f; cx = sx + f; cy = sy; a0 = Math.PI / 2; }
      add('rect', {x: sx, y: sy, width: f, height: f, class: 'dzphi-sq', style: `--q:${(i + 1) / fib.length}`});
      const p = t => [cx + f * Math.cos(a0 + t), cy + f * Math.sin(a0 + t)].map(v => v.toFixed(3)).join(' ');
      d += (d ? ' L ' : 'M ') + p(0) + ` A ${f} ${f} 0 0 1 ` + p(Math.PI / 2);
    }
    add('path', {d, class: 'dzphi-spiral'});
    return s;
  }
  function phi() {
    if (MINI || document.body.classList.contains('dz-win') || document.getElementById('dzPhi')) return;
    const wrap = mk('div', {id: 'dzPhiWrap'});
    const btn = mk('button', {id: 'dzPhi', type: 'button', 'aria-haspopup': 'menu', 'aria-expanded': 'false', 'aria-controls': 'dzPhiMenu',
      'aria-label': 'DeezAI menu. Press Enter to open. Shift and arrow keys move it, Home puts it back.', title: 'DeezAI menu · drag to move'}, spiralSvg(46));
    const menu = mk('div', {id: 'dzPhiMenu', role: 'menu', 'aria-label': 'DeezAI pages', hidden: true});
    const items = DZ.LAUNCH.filter(([p]) => p !== PAGE).map(([p, label, ic]) => mk('a', {role: 'menuitem', href: withK(p), class: 'dzphi-item', tabindex: '-1'},
      mk('span', {class: 'dzphi-ic', 'aria-hidden': 'true'}, ic), mk('span', {}, label)));
    const helpBtn = document.getElementById('qhelp');
    if (helpBtn) items.unshift(mk('button', {role: 'menuitem', type: 'button', class: 'dzphi-item', tabindex: '-1', onclick: () => { close(); helpBtn.click(); }},
      mk('span', {class: 'dzphi-ic', 'aria-hidden': 'true'}, '?'), mk('span', {}, 'Ask the helper')));
    menu.append(...items); wrap.append(menu, btn); document.body.append(wrap);
    const KEYPOS = 'dz-phi-pos', SZ = 64;
    const home = () => ({x: innerWidth - SZ - 22, y: Math.round(innerHeight / PHI - SZ / 2)});   // the golden section of the screen height
    const clamp = p => ({x: Math.min(Math.max(4, p.x), innerWidth - SZ - 4), y: Math.min(Math.max(4, p.y), innerHeight - SZ - 4)});
    let pos = ls.get(KEYPOS, null);
    const place = save => { pos = clamp(pos || home()); wrap.style.left = pos.x + 'px'; wrap.style.top = pos.y + 'px'; if (save) ls.set(KEYPOS, pos); if (!menu.hidden) fan(); };
    function fan() {                                   // a curved column, like the finger holes of a rotary dial: it opens towards the middle of the screen
      const cx = pos.x + SZ / 2, cy = pos.y + SZ / 2, n = items.length, gap = 46, total = (n - 1) * gap;
      const R = Math.max(150, total / 2 + 40), left = cx > innerWidth / 2;
      const top = Math.min(Math.max(cy - total / 2, 26), innerHeight - 26 - total);   // keep the whole column on screen
      items.forEach((it, i) => { const y = top + i * gap, dy = y - cy, dx = Math.sqrt(Math.max(R * R - dy * dy, (R * 0.45) ** 2)) - R * 0.35;
        it.style.setProperty('--x', (SZ / 2 + (left ? -dx : dx)) + 'px'); it.style.setProperty('--y', (y - pos.y) + 'px');
        it.style.setProperty('--d', (i * 22) + 'ms'); it.classList.toggle('left', left); });
    }
    function open() { fan(); menu.hidden = false; btn.setAttribute('aria-expanded', 'true'); wrap.classList.add('open'); items[0] && items[0].focus(); }
    function close(refocus) { if (menu.hidden) return; menu.hidden = true; btn.setAttribute('aria-expanded', 'false'); wrap.classList.remove('open'); if (refocus) btn.focus(); }
    DZ.phiOpen = open; DZ.phiClose = close;
    btn.addEventListener('pointerdown', e => {
      if (e.button) return;
      const sx = e.clientX, sy = e.clientY, start = {...pos}; let moved = false;
      btn.setPointerCapture && btn.setPointerCapture(e.pointerId);
      const mv = ev => { const dx = ev.clientX - sx, dy = ev.clientY - sy; if (!moved && Math.hypot(dx, dy) < 5) return;
        if (!moved) { moved = true; close(); wrap.classList.add('drag'); } pos = {x: start.x + dx, y: start.y + dy}; place(false); };
      const up = () => { btn.removeEventListener('pointermove', mv); btn.removeEventListener('pointerup', up); btn.removeEventListener('pointercancel', up);
        wrap.classList.remove('drag'); if (moved) { place(true); btn.dataset.dragged = '1'; setTimeout(() => delete btn.dataset.dragged, 0); } };
      btn.addEventListener('pointermove', mv); btn.addEventListener('pointerup', up); btn.addEventListener('pointercancel', up);
    });
    btn.addEventListener('click', () => { if (btn.dataset.dragged) return; menu.hidden ? open() : close(true); });
    btn.addEventListener('keydown', e => {
      if (e.key === 'Home') { e.preventDefault(); pos = home(); place(true); return; }
      const k = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key];
      if (k && e.shiftKey) { e.preventDefault(); pos = {x: pos.x + k[0] * 24, y: pos.y + k[1] * 24}; place(true); }
      else if (k && !e.shiftKey && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) { e.preventDefault(); open(); }
    });
    menu.addEventListener('keydown', e => {
      const i = items.indexOf(document.activeElement);
      if (e.key === 'Escape') { e.preventDefault(); close(true); }
      else if (['ArrowDown', 'ArrowRight'].includes(e.key)) { e.preventDefault(); items[(i + 1) % items.length].focus(); }
      else if (['ArrowUp', 'ArrowLeft'].includes(e.key)) { e.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }
      else if (e.key === 'Home') { e.preventDefault(); items[0].focus(); } else if (e.key === 'End') { e.preventDefault(); items[items.length - 1].focus(); }
      else if (e.key === 'Tab') close();
    });
    addEventListener('pointerdown', e => { if (!wrap.contains(e.target)) close(); }, true);
    addEventListener('resize', () => place(false));
    place(false);
  }

  /* ---------------- multi-shaded tabs: each tab one step along a light-to-dark (or dark-to-light) ramp ----------------
     Works on every tab strip (.tabs, the dashboard side menu, role=tablist) with two or more entries.
     In light mode shades go light -> dark, in dark mode dark -> light, so the strip reads as one gradient;
     the active tab keeps its solid, high-contrast style. Text colour never changes, so contrast stays AA. */
  function shadeTabs() {
    const strips = [...document.querySelectorAll('nav.tabs, .tabs[role=tablist], [role=tablist], #navlinks')];
    strips.forEach(st => {
      const tabs = [...st.children].filter(n => n.matches('a,button,[role=tab]') && !n.hidden && getComputedStyle(n).display !== 'none');
      st.classList.toggle('dz-shaded', tabs.length > 1);
      if (tabs.length < 2) return;
      const dark = document.documentElement.dataset.theme === 'dark' || document.body.classList.contains('dz-dark');
      const lo = dark ? 30 : 6, hi = dark ? 6 : 30, n = tabs.length;
      tabs.forEach((t, i) => { const p = lo + (hi - lo) * i / (n - 1), q = lo + (hi - lo) * Math.min(i + 1, n - 1) / (n - 1);
        t.style.setProperty('--dz-s0', p.toFixed(1) + '%'); t.style.setProperty('--dz-s1', q.toFixed(1) + '%');
        if (t.tagName === 'A' && st.matches('nav.tabs, #navlinks')) { t.classList.contains('on') ? t.setAttribute('aria-current', 'location') : t.removeAttribute('aria-current'); } });
    });
  }
  const shadeMo = new MutationObserver(() => { clearTimeout(shadeMo.t); shadeMo.t = setTimeout(shadeTabs, 60); });

  function start() {
    mo.observe(document.body, {subtree: true, childList: true, characterData: true});
    scan(document.body);
    deep(); new MutationObserver(deep).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
    document.body.classList.add('dz-p-' + (PAGE.replace(/\W/g, '') || 'dash'));
    spectrum(); buildDock(); winMode(); popButtons(); applyMoved(); folds();
    phi(); shadeTabs();
    document.querySelectorAll('nav.tabs, [role=tablist], #navlinks').forEach(st => shadeMo.observe(st, {subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'hidden', 'aria-selected']}));
    new MutationObserver(shadeTabs).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
    if (KEY) document.querySelectorAll('a[href^="/"]:not([href*="k="])').forEach(a => { if (!a.classList.contains('dz-nok')) a.setAttribute('href', withK(a.getAttribute('href').split('#')[0]) + (a.getAttribute('href').includes('#') ? '#' + a.getAttribute('href').split('#')[1] : '')); });
  }
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', start) : start();
})();
