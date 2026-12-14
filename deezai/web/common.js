/* Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
   Shared on every DeezAI page: the run log (everything you start is kept in Outputs), live
   "checking" progress with time, screenshots, pop-out windows, the deep-dive background and
   the plum-to-mauve top buttons. Kept in this browser only (localStorage); nothing is sent. */
(function () {
  if (window.DZ) return;
  const DZ = window.DZ = {};
  const Q = new URLSearchParams(location.search), KEY = Q.get('k');
  const PAGE = location.pathname;
  const NONCE = (document.currentScript && document.currentScript.nonce) || '';   // this page's CSP nonce, for the prerender rule below
  const PAGES = {'/': 'Dashboard', '/security': 'Security lab', '/secmine': 'Security analytics', '/lab': 'Data lab', '/stats': 'Computer statistics',
    '/crypto': 'Cryptography & quantum', '/hardware': 'Hardware lab', '/cloud': 'VMs, containers & cloud', '/trust': 'Is DeezAI safe?', '/index': 'Index', '/code': 'Code editors & agent managers', '/notes': 'Notepad & safe paste', '/reading': 'Reading list', '/router': 'Router, provider & VPN',
    '/ctf': 'CTF corner & cyber awareness', '/mini': 'Mini window', '/outputs': 'Outputs'};
  DZ.PAGES = PAGES;
  const MINI = PAGE === '/mini';
  const withK = u => KEY ? u + (u.includes('?') ? '&' : '?') + 'k=' + encodeURIComponent(KEY) : u;
  DZ.withK = withK;
  const mk = (tag, attrs, ...kids) => { const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) { if (v == null || v === false) continue; if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v); }
    for (const c of kids.flat()) if (c != null && c !== false) n.append(c.nodeType ? c : document.createTextNode(String(c))); return n; };
  DZ.mk = mk;

  /* ---------------- text size (#118): a slider in the ⏻ menu, 90% to 150%, kept in this browser. Only the page's content
     (its .wrap or <main>) grows, and it reflows to the window's width, so text always fits the screen; the bars stay put. */
  const SIZE_KEY = 'deezai-text-size';
  DZ.textSizeNow = () => { let n = 100; try { n = +localStorage.getItem(SIZE_KEY) || 100; } catch (e) {} return Math.max(90, Math.min(150, n)); };
  DZ.textSize = v => {
    const n = Math.max(90, Math.min(150, Math.round((+v || 100) / 5) * 5)), root = document.documentElement;
    root.style.setProperty('--dz-size', String(n / 100)); root.toggleAttribute('data-dz-size', n !== 100);
    try { localStorage.setItem(SIZE_KEY, String(n)); } catch (e) {}
    return n;
  };
  DZ.textSize(DZ.textSizeNow());

  /* ---------------- the run log ---------------- */
  const STORE = 'deezai-runs', DURS = 'deezai-durations', SECS = 'deezai-runs-sec', MAXRUNS = 150, MAXRES = 60000;
  // never kept: polling, passcodes, vault, keys, notes and chats
  const SKIP = /^\/api\/(token|state|progress|net-progress|sec\/(status|set|unlock|lock|data)|vault\/|brain$|brain-save|brain-test|notes|reading|chats|chat-|place-|abacus|usage|meter$|hub$|tracker$|report-count|report-options|data-groups|editors|stats$|servers$|cloud$)/;
  const SECURE = /^\/api\/(sec\/|secmine\/|ctf\/)/;          // results stay in this tab only, like the Security lab passcode
  const CATS = [[/^\/api\/spot/, 'Spot checks'], [/^\/api\/check$/, 'Full checks'], [/^\/api\/datalab\//, 'Data lab'], [/^\/api\/secmine\//, 'Security analytics'],
    [/^\/api\/(scan-network|scan-nearby|ports|router|isp|unifi|vpn|containers)/, 'Network'], [/^\/api\/ctf\//, 'CTF corner'], [/^\/api\/sec\/cve/, 'Security lab'],
    [/^\/api\/(ask|brain-pull|brain-backup)/, 'Helper'], [/^\/api\/(airplane|online|notice|practice|meter-toggle|budget)/, 'Settings']];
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
    try { bc && bc.postMessage('out'); localStorage.setItem('deezai-signout', String(Date.now())); sessionStorage.removeItem('deezai-sec'); localStorage.removeItem('deezai-helper-chat'); } catch (e) {} await ofetch('/signin/api' + (KEY ? '?k=' + encodeURIComponent(KEY) : ''), {method: 'POST', headers: Object.assign({'Content-Type': 'application/json'}, KEY ? {'X-Key': KEY} : {}), body: '{"action":"logout"}'});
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
  /* ---------------- light / dark, on every page, and which side the Activity bar sits ---------------- */
  const ALWAYS_DARK = ['/security', '/ctf', '/secmine'];      // the Security lab is obsidian by design
  const themeNow = () => { let t = null; if (ALWAYS_DARK.includes(PAGE)) { try { t = localStorage.getItem('aiw-theme'); } catch (e) {} }
    return t || document.documentElement.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'); };
  const themeIcon = () => { const b = $c('dzTheme'); if (!b) return; const dk = themeNow() === 'dark';
    b.textContent = dk ? '☀' : '☾'; b.title = dk ? 'Light mode (every page)' : 'Dark mode (every page)'; b.setAttribute('aria-label', b.title); };
  DZ.toggleTheme = () => {
    const next = themeNow() === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('aiw-theme', next); } catch (e) {}
    if (typeof window.setThemeButton === 'function') window.setThemeButton();   // the dashboard's own button keeps in step
    themeIcon();
    if (ALWAYS_DARK.includes(PAGE)) DZ.toast && DZ.toast(`The Security lab is always dark. ${next === 'dark' ? 'Dark' : 'Light'} mode is now set for the other pages.`);
  };
  addEventListener('storage', e => { if (e.key === 'aiw-theme' && e.newValue) { document.documentElement.dataset.theme = e.newValue; themeIcon();
    if (typeof window.setThemeButton === 'function') window.setThemeButton(); } });                   // another tab changed it
  new MutationObserver(themeIcon).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
  DZ.dockSide = right => { document.body.classList.toggle('dz-dock-right', !!right);
    try { localStorage.setItem('deezai-dock-side', right ? 'right' : 'left'); } catch (e) {}
    const b = $c('dzSide'); if (b) { b.title = right ? 'Move this bar to the left' : 'Move this bar to the right'; b.setAttribute('aria-label', b.title); } };
  /* Airplane mode on every page: one press turns it on (with the profile chosen on the dashboard) or off. */
  function airButton() {
    const HDR = Object.assign({'Content-Type': 'application/json', 'X-AIW-Token': '__AIW_TOKEN__'}, KEY ? {'X-Key': KEY} : {});
    const b = mk('button', {type: 'button', id: 'dzAir', 'aria-pressed': 'false'}, '✈');
    let st = null;
    const show = a => { st = a; const on = !!(a && a.on);
      const name = a && a.profiles && a.profiles[a.profile] ? a.profiles[a.profile].name : '';
      b.classList.toggle('is-on', on); b.setAttribute('aria-pressed', String(on));
      b.title = on ? `Airplane mode is on (${name}). Press to turn it off.` : `Airplane mode is off. Press to turn it on${name ? ' (' + name + ')' : ''}. Choose what it switches off on the dashboard.`;
      b.setAttribute('aria-label', on ? 'Airplane mode: turn off' : 'Airplane mode: turn on'); };
    b.onclick = async () => { try {
        const r = await fetch(withK('/api/airplane'), {method: 'POST', headers: HDR, body: JSON.stringify({on: !(st && st.on)})}); const j = await r.json();
        if (!r.ok || j.ok === false) { DZ.toast && DZ.toast(j.message || 'Airplane mode can only be changed on this computer by an owner or user.'); return; }
        show(j.airplane); DZ.toast && DZ.toast(j.airplane.on ? '✈ Airplane mode on: ' + (j.airplane.off || []).map(g => j.airplane.groups[g].name).join(', ') + ' switched off.' : 'Airplane mode off.');
        document.dispatchEvent(new CustomEvent('dz-airplane', {detail: j.airplane}));
      } catch (e) {} };
    DZ.setAirplaneShown = show;
    fetch(withK('/api/airplane'), {headers: HDR}).then(r => r.json()).then(show).catch(() => show(null));
    return b;
  }
  // ⏻ opens a small menu: the tennis screensaver (to show it off, or to step away) or sign out
  function powerButton() {
    const b = mk('button', {type: 'button', id: 'dzPower', 'aria-haspopup': 'dialog', 'aria-expanded': 'false', 'aria-label': 'Power: screensaver or sign out', title: 'Start the tennis screensaver, switch it on or off, or sign out'}, '⏻');
    const box = mk('div', {id: 'dzPowerMenu', role: 'dialog', 'aria-label': 'Power', hidden: ''});
    const item = (icon, txt, sub, fn) => mk('button', {type: 'button', onclick: () => { show(false); fn(); }},
      mk('span', {class: 'dz-pi', 'aria-hidden': 'true'}, icon), mk('span', {}, txt, mk('small', {}, sub)));
    // switch the screensaver starting by itself on or off, and choose the wait; the same setting as the list in the game
    function saverSwitch() {
      const S = window.DZSaver, m = S.minutes(), on = m > 0;
      const sw = mk('button', {type: 'button', class: 'dz-sw', role: 'switch', 'aria-checked': String(on), id: 'dzSaverOn',
        onclick: () => { S.setMinutes(on ? 0 : S.lastOn()); show(true, 'dzSaverOn'); }},
        mk('span', {class: 'dz-pi', 'aria-hidden': 'true'}, on ? '🟢' : '⚪'),
        mk('span', {}, 'Start by itself: ' + (on ? 'on' : 'off'), mk('small', {}, on ? `After ${m} minutes without use` : 'Only when you start it')));
      const kids = [sw];
      if (on) {
        const sel = mk('select', {id: 'dzSaverWait', 'aria-label': 'Wait before the screensaver starts', onchange: e => { S.setMinutes(+e.target.value); show(true, 'dzSaverWait'); }},
          ...[2, 5, 10, 15].map(v => mk('option', {value: String(v), ...(v === m ? {selected: ''} : {})}, `After ${v} minutes`)));
        kids.push(mk('label', {class: 'dz-wait'}, 'Wait ', sel));
      }
      kids.push(mk('small', {class: 'dz-note'}, 'Not a lock: anyone can press Esc to come back.'));
      return mk('div', {class: 'dz-saverset', role: 'group', 'aria-label': 'Screensaver'}, ...kids);
    }
    function sizeSlider() {                                   // #118: text size, live as you slide
      const n = DZ.textSizeNow(), out = mk('output', {id: 'dzSizeOut', for: 'dzSize'}, n + '%');
      const range = mk('input', {type: 'range', id: 'dzSize', min: '90', max: '150', step: '5', value: String(n), 'aria-valuetext': n + '%',
        oninput: e => { const v = DZ.textSize(e.target.value); out.textContent = v + '%'; e.target.setAttribute('aria-valuetext', v + '%'); }});
      return mk('div', {class: 'dz-sizeset', role: 'group', 'aria-label': 'Text size'},
        mk('label', {for: 'dzSize'}, mk('span', {class: 'dz-pi', 'aria-hidden': 'true'}, 'Aa'), mk('span', {}, 'Text size ', out,
          mk('small', {}, 'The page reflows to fit your screen; the bars stay the same'))),
        range, mk('button', {type: 'button', class: 'dz-sizereset', onclick: () => { DZ.textSize(100); show(true, 'dzSize'); }}, 'Back to 100%'));
    }
    function show(on, keep) {
      box.hidden = !on; b.setAttribute('aria-expanded', String(on)); if (!on) return;
      box.replaceChildren(
        ...(window.DZSaver ? [item('🎾', 'Screensaver: tennis', 'Start it now · scroll on it to choose 1 or 2 players', () => window.DZSaver.start()), saverSwitch()] : []),
        item('⛶', DZ.isFull() ? 'Leave full screen' : 'Full screen', FS_OK ? 'Hide the browser bars · Alt+Shift+F · Esc leaves' : 'This browser cannot: add DeezAI to the Home Screen or install the app', () => DZ.fullScreen()),
        sizeSlider(),
        item('⏻', 'Sign out', 'Off: sign out of DeezAI in this browser', () => DZ.signOut()));
      const r = b.getBoundingClientRect();                       // just above the bottom bar, lined up with the button
      box.style.bottom = (innerHeight - r.top + 8) + 'px';
      box.style.left = Math.max(10, Math.min(r.right - box.offsetWidth, innerWidth - box.offsetWidth - 10)) + 'px';
      (keep && $c(keep) || box.querySelector('button')).focus();
    }
    b.onclick = e => { e.stopPropagation(); show(box.hidden); };
    box.addEventListener('click', e => e.stopPropagation());
    box.addEventListener('keydown', e => {
      const items = [...box.querySelectorAll('button, select, input')], i = items.indexOf(document.activeElement);
      if (e.key === 'Escape') { e.preventDefault(); show(false); b.focus(); }
      else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && !/^(SELECT|INPUT)$/.test(document.activeElement.tagName)) { e.preventDefault(); items[(i + (e.key === 'ArrowDown' ? 1 : items.length - 1)) % items.length].focus(); }
    });
    document.addEventListener('click', () => { if (!box.hidden) show(false); });
    document.body.append(box);
    return b;
  }
  function buildDock() {
    if (MINI || PAGE === '/outputs') return;
    dock = mk('div', {id: 'dzDock', role: 'region', 'aria-label': 'Activity and screenshots'},
      mk('button', {type: 'button', id: 'dzAct', 'aria-expanded': 'false', title: 'Activity: everything you started, with live progress (Alt+Shift+O opens Outputs)',
        onclick: () => { if (openList) DZ.seen(shown); openList = !openList; if (openList) showFavs(false); $c('dzAct').setAttribute('aria-expanded', String(openList)); live(); }}, '⚡ Activity ', mk('span', {id: 'dzCount', class: 'dz-count'})),
      mk('button', {type: 'button', title: 'Outputs window: every result you ran, with a side menu', onclick: () => DZ.openOutputs()}, 'Outputs ↗'),
      mk('button', {type: 'button', id: 'dzSnap', title: 'Screenshot of this page or another window (Alt+Shift+P)', 'aria-label': 'Take a screenshot', onclick: () => DZ.snap()}, '📷'),
      airButton(),
      mk('button', {type: 'button', id: 'dzTheme', onclick: () => DZ.toggleTheme()}),
      mk('button', {type: 'button', id: 'dzSide', onclick: () => DZ.dockSide(!document.body.classList.contains('dz-dock-right'))}, '⇄'),
      powerButton());
    liveBox = mk('div', {id: 'dzLive', 'aria-live': 'polite', hidden: ''});
    document.body.append(liveBox, dock);
    themeIcon(); let side = 'left'; try { side = localStorage.getItem('deezai-dock-side') || 'left'; } catch (e) {} DZ.dockSide(side === 'right');
    live(); setInterval(() => { if (!liveBox.hidden) live(); else if (DZ.runs().some(r => r.status === 'running')) live(); }, 250);
    addEventListener('storage', e => { if (e.key === STORE) live(); });
  }
  addEventListener('keydown', e => { if (!e.altKey || !e.shiftKey) return;
    if (e.code === 'KeyP') { e.preventDefault(); DZ.snap(); } else if (e.code === 'KeyO') { e.preventDefault(); DZ.openOutputs(); } else if (e.code === 'KeyF') { e.preventDefault(); DZ.fullScreen(); } });

  /* ---------------- full screen: hide the browser's bars ---------------- */
  // A page can ask for full screen only when you press something, and the browser always drops it when you open another
  // page. So once you have asked, DeezAI remembers (in this browser) and offers to go back in on the next page: the next
  // tap or key press does it. F11 (Ctrl+Cmd+F on a Mac) keeps full screen across pages with no help from us, and an
  // installed DeezAI app has no browser bars at all; iPhone Safari allows neither, so we say so.
  const FS_KEY = 'deezai-fullscreen', de = document.documentElement;
  const FS_OK = !!(de.requestFullscreen || de.webkitRequestFullscreen);
  const fsEl = () => document.fullscreenElement || document.webkitFullscreenElement || null;
  let pageGone = false; addEventListener('pagehide', () => { pageGone = true; });
  DZ.isFull = () => !!fsEl();
  DZ.fullScreen = function () {
    if (!FS_OK) { DZ.toast('This browser cannot hide its bars from a page. Add DeezAI to the Home Screen, or install it as an app, to get rid of them.'); return; }
    if (fsEl()) { try { ls.set(FS_KEY, false); } catch (e) {} (document.exitFullscreen || document.webkitExitFullscreen).call(document); return; }
    try { ls.set(FS_KEY, true); } catch (e) {}
    const p = (de.requestFullscreen || de.webkitRequestFullscreen).call(de); if (p && p.catch) p.catch(() => DZ.toast('The browser did not allow full screen just now. Try the button again.'));
    DZ.toast('Full screen. Esc leaves it.');
  };
  function fullAgain() {                                       // this page was opened while you had full screen on
    if (!FS_OK || !ls.get(FS_KEY, false) || fsEl()) return;
    const pill = mk('button', {type: 'button', id: 'dzFullAgain', 'aria-label': 'Return to full screen', title: 'Return to full screen (or press any key)'}, '⛶ Tap to return to full screen');
    const go = () => { pill.remove(); removeEventListener('pointerup', go, true); removeEventListener('keydown', go, true); DZ.fullScreen(); };
    pill.addEventListener('click', e => { e.stopPropagation(); go(); });
    addEventListener('pointerup', go, {capture: true, once: true}); addEventListener('keydown', go, {capture: true, once: true});    // touch only counts as a press on release
    document.body.append(pill);
    document.addEventListener('fullscreenchange', () => pill.remove(), {once: true});
  }
  document.addEventListener('fullscreenchange', () => { if (!fsEl() && !pageGone) { try { ls.set(FS_KEY, false); } catch (e) {} } });   // Esc: stay out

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
      // one ⋯ menu for the window's utilities (#88): favourite, its own window, move it out, screenshot
      const box = mk('div', {class: 'dz-pop'}), list = mk('div', {class: 'dz-popmenu', role: 'menu', hidden: '', 'aria-label': 'More for ' + t});
      const opener = mk('button', {type: 'button', class: 'dz-popbtn', 'aria-haspopup': 'menu', 'aria-expanded': 'false', 'aria-label': 'More for ' + t, title: 'Favourite, open on its own, move out, screenshot'}, '⋯');
      const item = (cls, label, run) => mk('button', {type: 'button', role: 'menuitem', class: 'dz-mi' + (cls ? ' ' + cls : ''), onclick: () => { closePops(); run(); }}, label);
      list.append(item('dz-favbtn', '☆ Add to favourites', () => { const k = PAGE + '#' + s.id; setFav(k, headText(s) || s.id, !isFav(k)); }));
      const own = s.querySelector('.popout');                                 // a page's own pop-out (the dashboard's) moves into the menu too
      list.append(item('', '⧉ Open in its own window', () => (own ? own.click() : DZ.popOut(s.id, t)))); if (own) own.classList.add('dz-inmenu');
      list.append(item('', '⇱ Move to its own window', () => DZ.moveOut(s.id, t)), item('', '📷 Screenshot', () => DZ.snap(s, t)));
      opener.onclick = e => { e.stopPropagation(); const open = list.hidden; closePops(); if (open) { list.hidden = false; opener.setAttribute('aria-expanded', 'true'); box.classList.add('open'); list.querySelector('button').focus(); } };
      list.addEventListener('keydown', e => { const its = [...list.querySelectorAll('button')], i = its.indexOf(document.activeElement);
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); its[(i + (e.key === 'ArrowDown' ? 1 : -1) + its.length) % its.length].focus(); }
        else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closePops(); opener.focus(); } else if (e.key === 'Tab') closePops(); });
      box.append(opener, list);
      s.classList.add('dz-pophost'); s.prepend(box);
    });
    paintFavs();
  }
  DZ.refreshPops = popButtons;
  function closePops() { document.querySelectorAll('.dz-pop.open').forEach(b => { b.classList.remove('open'); b.querySelector('.dz-popmenu').hidden = true; b.querySelector('.dz-popbtn').setAttribute('aria-expanded', 'false'); }); }
  document.addEventListener('click', e => { if (!e.target.closest('.dz-popmenu')) closePops(); });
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
    if (PAGE === '/tutorials') {                                  // #118: a tutorial in its own window shows only the way back
      document.body.classList.add('dz-win-bare');
      document.body.prepend(mk('div', {id: 'dzWinBar', class: 'dz-winback'}, mk('a', {href: withK('/tutorials') + '#' + id}, '← Code tutorials')));
      return;
    }
    const barEl = mk('div', {id: 'dzWinBar'}, mk('span', {}, mk('small', {}, PAGES[PAGE] || ''), mk('b', {}, t)),
      mk('button', {type: 'button', onclick: async () => { try { await navigator.clipboard.writeText(tgt.innerText); DZ.toast('Copied the text of this window.'); } catch (e) { DZ.toast('Select the text and press Ctrl+C.'); } }}, 'Copy text'),
      mk('button', {type: 'button', onclick: () => DZ.snap(tgt, t)}, '📷 Screenshot'),
      mk('button', {type: 'button', id: 'dzWinFav', 'aria-pressed': 'false', onclick: () => { const k = PAGE + '#' + id; setFav(k, t, !isFav(k)); }}, '☆'),
      mk('label', {class: 'dz-only'}, mk('input', {type: 'checkbox', ...(moved().includes(id) ? {checked: ''} : {}), onchange: e => setMoved(id, e.target.checked)}), 'Only in this window (tidy the main page)'),
      mk('a', {href: withK(PAGE) + '#' + id, target: '_blank', rel: 'opener'}, 'Open the whole page ↗'));
    document.body.prepend(barEl);
  }

  /* ---------------- favourites: star a window; it, its tab and its menu button light up with stars ---------------- */
  // A favourite is a page (/lab) or a window on a page (/hardware#xr). Its tab (#xr) and its lab-bar menu button
  // (/hardware#xr) share that address, so one star lights up all three. Kept in this browser only: just the names
  // and addresses of DeezAI's own pages, nothing about you.
  const FAVS = 'deezai-favs', GOLD = ['#DFA86C', '#EBC58E', '#F2C27A'], GOLD_INK = '#8A4418';   // the Dashboard button's colours
  let favBox = null;
  const favs = () => { const f = ls.get(FAVS, []); return Array.isArray(f) ? f.filter(x => x && typeof x.k === 'string' && typeof x.n === 'string') : []; };
  const isFav = k => favs().some(f => f.k === k);
  const pageName = p => PAGES[p] || (p === PAGE ? clean(document.title.split('·')[0]) : '') || p;
  function setFav(k, n, on) {
    const l = favs().filter(f => f.k !== k);
    if (on) l.push({k, n: clean(n) || k, p: pageName(k.split('#')[0])});
    ls.set(FAVS, l.slice(-60)); paintFavs();
    DZ.toast && DZ.toast(on ? `★ ${clean(n)} added to your favourites (★ in the bottom bar).` : `${clean(n)} removed from your favourites.`);
  }
  DZ.favs = favs; DZ.setFav = setFav;
  function keyOf(href) { try { const u = new URL(href, location.href); return u.origin === location.origin ? u.pathname + (u.hash.length > 1 ? u.hash : '') : ''; } catch (e) { return ''; } }
  function star(cx, cy, r, fill) { let d = '';
    for (let i = 0; i < 10; i++) { const a = Math.PI / 5 * i - Math.PI / 2, q = i % 2 ? r * 0.45 : r; d += (i ? 'L' : 'M') + (cx + q * Math.cos(a)).toFixed(1) + ' ' + (cy + q * Math.sin(a)).toFixed(1); }
    return `<path d='${d}Z' fill='${fill}' stroke='${GOLD_INK}' stroke-width='.7' stroke-linejoin='round'/>`; }
  const svgUrl = (w, h, c) => `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='${w}' height='${h}'>${c}</svg>`)}")`;
  // a strip of small stars, drawn along the top and bottom edges of a tab or menu button (the CSS keeps the name clear)
  function starField(seed) { let x = seed * 7919 + 104729; const rnd = () => ((x = (x * 9301 + 49297) % 233280) / 233280);
    let c = ''; for (let i = 0; i < 5; i++) c += star(8 + i * 24 + rnd() * 10, 4.5, 2.6 + rnd() * 1.6, GOLD[i % 3]); return svgUrl(120, 9, c); }
  // a row of stars that sits on a window's top edge, clear of its title
  const TIARA = svgUrl(82, 19, [[9, 9.5, 7], [25, 10, 5], [41, 9.5, 8], [57, 10, 5], [73, 9.5, 7]].map(([x, y, r], i) => star(x, y, r, GOLD[i % 3])).join(''));
  function decorate(el, on, kind, seed) {
    if (!el) return;
    el.classList.toggle('dz-fav', on); el.classList.toggle('dz-fav-' + kind, on);
    let s = el.querySelector(':scope > .dz-stars');
    if (on && !s) { s = mk('i', {class: 'dz-stars', 'aria-hidden': 'true'}); s.style.setProperty('--dz-stars', kind === 'win' ? TIARA : starField(seed || 1)); el.append(s); }
    if (!on && s) s.remove();
    if (on) el.setAttribute('aria-description', 'Favourite'); else el.removeAttribute('aria-description');   // not by colour alone
  }
  function starBtn(b, on, name) { if (!b) return; b.textContent = b.classList.contains('dz-mi') ? (on ? '★ Remove from favourites' : '☆ Add to favourites') : (on ? '★' : '☆'); b.setAttribute('aria-pressed', String(on));
    b.title = on ? 'A favourite: press to remove it' : 'Add to favourites (★ in the bottom bar)';
    b.setAttribute('aria-label', on ? `Remove ${name} from favourites` : `Add ${name} to favourites`); }
  function paintFavs() {
    const keys = new Set(favs().map(f => f.k));
    document.querySelectorAll('.dz-pophost[id]').forEach(s => { const on = keys.has(PAGE + '#' + s.id); decorate(s, on, 'win');
      starBtn(s.querySelector(':scope > .dz-pop .dz-favbtn'), on, headText(s) || s.id); });
    const w = Q.get('win') || (PAGE === '/' && Q.get('only'));
    if (w && $c('dzWinFav')) { const tgt = document.getElementById(w); starBtn($c('dzWinFav'), keys.has(PAGE + '#' + w), headText(tgt) || w); }
    document.querySelectorAll('.tabs a[href^="#"], .tabs [role=tab][data-p]').forEach((t, i) => decorate(t, keys.has(PAGE + '#' + (t.dataset.p || t.getAttribute('href').slice(1))), 'tab', i + 3));
    document.querySelectorAll('#dzLabs .dz-lgrp').forEach((g, i) => {
      const items = [...g.querySelectorAll('.dz-lmenu a')];
      items.forEach((a, j) => decorate(a, keys.has(keyOf(a.href)), 'menu', i * 20 + j + 5));
      const main = g.querySelector('.dz-lab'); decorate(main, !!main && keys.has(keyOf(main.href)), 'lab', i + 2);
      const more = g.querySelector('.dz-lmore'); if (more) more.classList.toggle('dz-hasfav', items.some(a => keys.has(keyOf(a.href))));   // a favourite inside this menu
    });
    const fb = $c('dzFav'); if (fb) { fb.classList.toggle('is-on', keys.size > 0); fb.querySelector('.dz-count').textContent = keys.size ? String(keys.size) : ''; }
    if (favBox && !favBox.hidden) drawFavs();
  }
  DZ.paintFavs = paintFavs;
  function drawFavs() {
    const l = favs().sort((a, b) => (a.p || '').localeCompare(b.p || '') || a.n.localeCompare(b.n));
    const here = isFav(PAGE), name = pageName(PAGE);
    favBox.replaceChildren(
      mk('div', {class: 'dz-fhead'}, mk('b', {}, '★ Favourites'), mk('button', {type: 'button', class: 'dz-fx', 'aria-label': 'Close favourites', title: 'Close (Esc)', onclick: () => showFavs(false)}, '✕')),
      l.length ? mk('ul', {}, ...l.map((f, i) => { const [path, id] = f.k.split('#');
        const a = mk('a', {href: withK(path) + (id ? '#' + id : ''), class: 'dz-nok'}, mk('span', {}, f.n), f.n !== f.p ? mk('small', {}, f.p || '') : null);
        a.addEventListener('click', () => showFavs(false)); decorate(a, true, 'menu', i + 40);
        return mk('li', {}, a, mk('button', {type: 'button', class: 'dz-fx', title: 'Remove from favourites', 'aria-label': `Remove ${f.n} from favourites`, onclick: () => setFav(f.k, f.n, false)}, '✕')); }))
        : mk('p', {class: 'dz-fnone'}, 'No favourites yet. Press ☆ at the top right of any window, beside ⧉, to add it. Its tab and menu button light up too.'),
      mk('div', {class: 'dz-foot'}, mk('button', {type: 'button', onclick: () => setFav(PAGE, name, !here)}, here ? `★ Remove ${name}` : `☆ Add ${name} (this page)`)));
  }
  function showFavs(on) {
    if (!favBox) return; const fb = $c('dzFav');
    if (on && !favBox.hidden) on = false;
    favBox.hidden = !on; fb && fb.setAttribute('aria-expanded', String(on));
    if (!on) return;
    if ($c('dzAct') && $c('dzAct').getAttribute('aria-expanded') === 'true') $c('dzAct').click();      // one panel at a time
    drawFavs();
    // open just above the bottom bar, on whichever side it sits
    const r = $c('dzDock').getBoundingClientRect();
    favBox.style.bottom = (innerHeight - r.top + 8) + 'px';
    favBox.style.left = Math.max(10, Math.min(r.left, innerWidth - favBox.offsetWidth - 10)) + 'px';
    (favBox.querySelector('ul a') || favBox.querySelector('.dz-foot button')).focus();
  }
  DZ.showFavs = showFavs;
  function favourites() {
    const dk = $c('dzDock');
    if (dk) {
      const fb = mk('button', {type: 'button', id: 'dzFav', 'aria-expanded': 'false', 'aria-haspopup': 'dialog', 'aria-label': 'Favourites',
        title: 'Favourites: the windows and pages you starred', onclick: e => { e.stopPropagation(); showFavs(true); }}, '★', mk('span', {class: 'dz-count'}));
      dk.insertBefore(fb, $c('dzTheme'));
      favBox = mk('div', {id: 'dzFavs', role: 'dialog', 'aria-label': 'Favourites', hidden: ''});
      favBox.addEventListener('click', e => e.stopPropagation());
      favBox.addEventListener('keydown', e => { if (e.key === 'Escape') { showFavs(false); fb.focus(); } });
      document.addEventListener('click', () => { if (!favBox.hidden) showFavs(false); });
      document.body.append(favBox);
    }
    addEventListener('storage', e => { if (e.key === FAVS) paintFavs(); });    // starred in another window
    paintFavs();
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
    shutters();
  }

  /* ---------------- interactive windows (data-dz-nofold) fold down to their title instead ---------------- */
  // Clipping a tool (a tutorial's steps, the organisation builder, the data analyser) to a few lines would cut it in half,
  // so a long one gets "Fold away ▴ / Open ▾" on its title line. It starts open; the choice is remembered per page (#84).
  const SHUT = 'deezai-shut';
  const shutList = () => ls.get(SHUT, {})[PAGE] || [];
  function setShut(id, on) { const all = ls.get(SHUT, {}); const l = new Set(all[PAGE] || []); on ? l.add(id) : l.delete(id); all[PAGE] = [...l]; ls.set(SHUT, all); }
  function shutters() {
    if (document.body.classList.contains('dz-win')) return;               // a window of its own shows its one window open
    document.querySelectorAll('section[id][data-dz-nofold], .card[id][data-dz-nofold]').forEach(s => {
      if (s.parentElement.closest('section[id], .card[id]') || s.closest('dialog') || s.querySelector(':scope > .dz-shut-btn')) return;
      const h = s.querySelector(':scope > h2'); if (!h) return;
      if (s.scrollHeight < FOLD_AT) {                                         // its contents may still be loading: try again once it grows
        if (!s.dzShutWait) { s.dzShutWait = new ResizeObserver(() => { if (s.scrollHeight >= FOLD_AT) { s.dzShutWait.disconnect(); shutters(); } }); s.dzShutWait.observe(s); }
        return; }
      const btn = mk('button', {type: 'button', class: 'dz-shut-btn', 'aria-controls': s.id});
      const paint = () => { const on = s.classList.contains('dz-shut'); btn.textContent = on ? 'Open ▾' : 'Fold away ▴';
        btn.setAttribute('aria-expanded', String(!on)); btn.setAttribute('aria-label', (on ? 'Open ' : 'Fold away ') + h.textContent.trim()); };
      btn.onclick = () => { const on = !s.classList.contains('dz-shut'); s.classList.toggle('dz-shut', on); setShut(s.id, on); paint(); if (on) s.scrollIntoView({block: 'nearest'}); };
      const pop = s.querySelector(':scope > .dz-pop'); if (pop) btn.style.marginRight = (pop.offsetWidth + 8) + 'px';   // clear of the window's corner buttons
      if (s.hasAttribute('data-dz-shut-first')) {                            // #118: folded the first time it is seen; after that, your choice
        const seen = ls.get(SHUT + '-seen', {}), l = seen[PAGE] || [];
        if (!l.includes(s.id)) { l.push(s.id); seen[PAGE] = l; ls.set(SHUT + '-seen', seen); setShut(s.id, true); } }
      h.before(btn); if (shutList().includes(s.id)) s.classList.add('dz-shut'); paint();
    });
    if (shutters.done) return; shutters.done = true;                     // the link handler once, however often the windows are checked
    const open = () => { const t = location.hash && document.getElementById(location.hash.slice(1)), s = t && t.closest('.dz-shut');
      if (s) { s.classList.remove('dz-shut'); setShut(s.id, false); const b = s.querySelector(':scope > .dz-shut-btn'); if (b) { b.textContent = 'Fold away ▴'; b.setAttribute('aria-expanded', 'true'); } } };
    addEventListener('hashchange', open); open();                         // a link into a folded window opens it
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

  /* ---------------- the top buttons: one solid main action (.p), the rest quiet (#88) ---------------- */
  // Was a plum-to-mauve spectrum, one colour per button; a design review asked for one clear primary action per page.
  function spectrum() {
    const btns = [...document.querySelectorAll('header .btn, header a.btn, header .homebtn, #dzSpec .btn')].filter(b => !b.classList.contains('p') && !b.closest('.searchbtn') && !b.closest('dialog'));
    btns.forEach(b => b.classList.add('dz-quiet'));                         // the Dashboard home button too: it matched the old honey tab
  }

  /* ---------------- the lab bar: Dashboard, Security lab and Hardware lab on every page ---------------- */
  const LABS = [
    {id: 'dash', name: 'Dashboard', href: '/', on: p => p === '/', items: [['Dashboard', '/'], ['Outputs', '/outputs'], ['Data lab', '/lab'], ['Computer statistics', '/stats'],
      ['Code editors & AI agent managers', '/code'], ['Router, provider & VPN', '/router'], ['Cryptography & encryption standards', '/crypto'], ['VMs, containers & cloud', '/cloud'], ['Host & accounts', '/hosting'], ['Is DeezAI safe?', '/trust']]},
    {id: 'sec', name: 'Security lab', href: '/security', on: p => ['/security', '/secmine', '/ctf'].includes(p), items: [['Security lab', '/security'], ['Security analytics', '/secmine'],
      ['CTF corner', '/ctf#start'], ['Red, blue & SOC (Wazuh dashboards)', '/ctf#soc'], ['Pentest hardware: how it works & defences', '/ctf#hak5'], ['Kali Linux & VMs', '/ctf#kali'],
      ['Firewall lab (OPNsense, pfSense, Suricata, Wazuh)', '/hardware#fw'], ['IoT & ICS: how they get hacked', '/hardware#iothack']]},
    {id: 'hw', name: 'Hardware lab', href: '/hardware', on: p => p === '/hardware' || p === '/cloud', items: [['XR headsets', '/hardware#xr'], ['Compute silicon & AI limits', '/hardware#silicon'],
      ['AI limits calculator', '/hardware#calc'], ['Small models & guard rails', '/hardware#slm'], ['Pi, Pico & HATs', '/hardware#boards'], ['Power supplies & PoE', '/hardware#power'], ['Cabinets & racks', '/hardware#racks'], ['Connectors & cables', '/hardware#connectors'], ['Node-RED: flows, dashboards, remote', '/hardware#nodered'], ['RF & everyday IoT', '/hardware#iot'], ['IoT & ICS: who, what, why, how they get hacked', '/hardware#iothack'],
      ['ICS, SCADA & PLCs', '/hardware#ics'], ['VMs, ISOs & Proxmox lab', '/cloud#vm'], ['Containers (Docker) tutorial', '/cloud#containers'], ['Cloud computing tutorial', '/cloud#cloud'], ['Firewall lab', '/hardware#fw'], ['Pentest hardware field guide', '/hardware#hak5']]},
    {id: 'tut', name: 'Code tutorials', href: '/tutorials', on: p => p === '/tutorials', items: [['All code tutorials', '/tutorials'],
      ['Bash, with an Active Directory-style organisation', '/tutorials#bash'], ['Python security tutorial', '/tutorials#python'], ['HTML and CSS security tutorial', '/tutorials#htmlcss'],
      ['SCADA and ladder logic tutorial', '/tutorials#scada'], ['C# security tutorial', '/tutorials#csharp'], ['JavaScript security tutorial', '/tutorials#javascript'],
      ['AI security tutorial', '/tutorials#ai'], ['Code editors (write and run the code)', '/code']]},
    {id: 'idx', name: 'Index', href: '/index', on: p => p === '/index', items: [['Index: letter wheel and search', '/index']]}];   /* web links are in the wheel itself (#118) */
  DZ.labOf = p => (LABS.find(L => L.on(p)) || {}).id || 'other';          // 'dash', 'sec', 'hw', 'tut', 'idx' or 'other': the widgets' logo takes its colour from this
  const ICON = {
    dash: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11 12 4l9 7"/><path d="M5 10v10h5v-6h4v6h5V10"/></svg>',
    sec: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 4.5 6v5.5c0 4.6 3.1 8.2 7.5 9.5 4.4-1.3 7.5-4.9 7.5-9.5V6z"/><rect x="9" y="11" width="6" height="5" rx="1"/><path d="M10.2 11V9.6a1.8 1.8 0 0 1 3.6 0V11"/></svg>',
    hw: '<span class="dz-ram" aria-hidden="true"><i></i><i></i><i></i><i></i></span>',
    tut: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m8 7-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/></svg>',
    idx: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></svg>'};
  function labBar() {
    if (MINI || PAGE === '/signin' || document.getElementById('dzLabs') || document.body.classList.contains('dz-win')) return;
    const bar = mk('div', {id: 'dzLabs', role: 'navigation', 'aria-label': 'DeezAI labs'});
    LABS.forEach(L => {
      const menu = mk('div', {class: 'dz-lmenu', role: 'menu', hidden: ''}, ...L.items.map(([t, u]) => mk('a', {href: withK(u.split('#')[0]) + (u.includes('#') ? '#' + u.split('#')[1] : ''), role: 'menuitem', class: 'dz-nok'}, t)));
      const main = mk('a', {href: withK(L.href), class: 'dz-lab dz-' + L.id + (L.on(PAGE) ? ' on' : ''), 'aria-current': L.on(PAGE) ? 'page' : null});
      main.innerHTML = ICON[L.id] + '<span></span>'; main.lastChild.textContent = L.name; main.classList.add('dz-nok');
      const more = mk('button', {type: 'button', class: 'dz-lmore dz-' + L.id, 'aria-expanded': 'false', 'aria-label': L.name + ' menu', title: L.name + ': every section'}, '▾');
      more.onclick = e => { e.stopPropagation(); const open = menu.hidden; bar.querySelectorAll('.dz-lmenu').forEach(m => m.hidden = true); bar.querySelectorAll('.dz-lmore').forEach(b => b.setAttribute('aria-expanded', 'false'));
        menu.hidden = !open; more.setAttribute('aria-expanded', String(open)); if (open) menu.querySelector('a').focus(); };
      bar.append(mk('div', {class: 'dz-lgrp', 'data-lab': L.id}, main, more, menu));   // data-lab: each button's speckle colour (#104)
    });
    const hide = mk('button', {type: 'button', id: 'dzLabsHide', class: 'dz-labshide', 'aria-label': 'Hide the top menu (Alt+Shift+B)', title: 'Hide the top menu. Alt+Shift+B or the ▾ Menu tab brings it back.',
      onclick: () => DZ.labsOff(true, true)}, '▴');
    const tab = mk('button', {type: 'button', id: 'dzLabsTab', hidden: '', 'aria-label': 'Show the top menu (Alt+Shift+B)', title: 'Show the top menu (Alt+Shift+B)',
      onclick: () => DZ.labsOff(false, true)}, '▾ Menu');
    bar.append(onlineSwitch(), hide);
    DZ.labsOff = (off, user) => {                                 // #118: kept in this browser
      document.body.classList.toggle('dz-labs-off', off); tab.hidden = !off;
      try { localStorage.setItem('deezai-labs-off', off ? '1' : '0'); } catch (e) {}
      if (user) (off ? tab : hide).focus();
    };
    addEventListener('keydown', e => { if (e.altKey && e.shiftKey && e.code === 'KeyB') { e.preventDefault(); DZ.labsOff(!document.body.classList.contains('dz-labs-off'), true); } });
    bar.classList.toggle('dz-has-on', LABS.some(L => L.on(PAGE)));
    document.addEventListener('click', () => { bar.querySelectorAll('.dz-lmenu').forEach(m => m.hidden = true); bar.querySelectorAll('.dz-lmore').forEach(b => b.setAttribute('aria-expanded', 'false')); });
    bar.addEventListener('keydown', e => { if (e.key === 'Escape') document.body.click(); });
    document.body.prepend(bar, tab);
    let off = false; try { off = localStorage.getItem('deezai-labs-off') === '1'; } catch (e) {}
    if (off) DZ.labsOff(true);
    // full-screen views (the dashboard's cube) start below the bar: they read its height from --dz-labs-h
    const setH = () => document.documentElement.style.setProperty('--dz-labs-h', bar.offsetHeight + 'px');
    setH(); if (window.ResizeObserver) new ResizeObserver(setH).observe(bar); else addEventListener('resize', setH);
  }


  /* ---------------- Online lookups: one switch, in the top bar on every page ---------------- */
  // Off = nothing leaves this computer. On = free lookups, and only when you press a button or ask.
  const ONLINE_USES = ['the internet provider and country of an address', 'CVE security news', 'Hugging Face model names',
    'a web page you paste into the helper', 'a cloud AI helper, if you chose one and saved its key'];
  function onlineSwitch() {
    const HDR = Object.assign({'Content-Type': 'application/json', 'X-AIW-Token': '__AIW_TOKEN__'}, KEY ? {'X-Key': KEY} : {});
    const label = mk('span', {}, 'Online: …');
    const btn = mk('button', {type: 'button', id: 'dzOnline', role: 'switch', 'aria-checked': 'false', class: 'dz-online',
      title: 'Online lookups. Off means nothing leaves this computer.'}, mk('i', {'aria-hidden': 'true'}), label);
    const pop = mk('div', {class: 'dz-onpop', hidden: '', role: 'dialog', 'aria-label': 'Online lookups'});
    const wrap = mk('div', {class: 'dz-ongrp'}, btn, pop);
    let on = false, can = true;
    const show = v => { on = !!v; btn.classList.toggle('is-on', on); btn.setAttribute('aria-checked', String(on));
      label.textContent = on ? 'Online lookups: On' : 'Online lookups: Off'; DZ.online = on;
      document.dispatchEvent(new CustomEvent('dz-online', {detail: on})); };
    const set = async v => { try { const r = await fetch(withK('/api/online'), {method: 'POST', headers: HDR, body: JSON.stringify({on: v})});
        if (!r.ok) { DZ.toast && DZ.toast('Only an owner or user account can change online lookups.'); return; } show(v);
        DZ.toast && DZ.toast(v ? 'Online lookups on: free services only, and only when you press a button or ask.' : 'Online lookups off: nothing leaves this computer.');
      } catch (e) {} pop.hidden = true; };
    btn.onclick = e => { e.stopPropagation(); if (!can) { DZ.toast && DZ.toast('View-only account: online lookups can be changed by an owner or user.'); return; }
      if (on) { set(false); return; }
      pop.replaceChildren(mk('b', {}, 'Turn online lookups on?'),
        mk('div', {}, 'DeezAI may then use free services, only when you press a button or ask, for:'),
        mk('ul', {}, ...ONLINE_USES.map(u => mk('li', {}, u))),
        mk('div', {class: 'dz-onq'}, 'Never sent: your files, notes, vault, keys or passwords. Turn it off again here at any time.'),
        mk('div', {class: 'dz-onrow'}, mk('button', {type: 'button', class: 'dz-onyes', onclick: () => set(true)}, 'Turn on'),
          mk('button', {type: 'button', onclick: () => { pop.hidden = true; }}, 'Not now')));
      pop.hidden = false; pop.querySelector('.dz-onyes').focus(); };
    pop.addEventListener('click', e => e.stopPropagation());
    document.addEventListener('click', () => { pop.hidden = true; });
    pop.addEventListener('keydown', e => { if (e.key === 'Escape') { pop.hidden = true; btn.focus(); } });
    DZ.setOnlineShown = show;                       // the dashboard's own checkbox keeps this in step
    fetch(withK('/api/me'), {headers: HDR}).then(r => r.json()).then(me => { can = me.role !== 'viewer'; show(me.online); if (!can) btn.classList.add('ro'); }).catch(() => {});
    return wrap;
  }
  /* ---------------- bokeh: soft, still glows in each tab's own colour (was small speckles) ---------------- */
  function speckle(color, w, h, n, seed) {
    let x = seed * 9301 + 49297;
    const rnd = () => ((x = (x * 9301 + 49297) % 233280) / 233280);
    const count = Math.max(5, Math.round(n * 0.5));
    let c = '';
    for (let i = 0; i < count; i++) {
      const rx = h * (0.07 + rnd() * 0.2), ry = rx * (0.6 + rnd() * 0.4), cx = rnd() * w, cy = rnd() * h, rot = (rnd() * 180).toFixed(0);
      const tr = `transform='rotate(${rot} ${cx.toFixed(1)} ${cy.toFixed(1)})'`;
      c += `<ellipse cx='${cx.toFixed(1)}' cy='${cy.toFixed(1)}' rx='${rx.toFixed(1)}' ry='${ry.toFixed(1)}' ${tr} fill='${color}' fill-opacity='${(0.45 + rnd() * 0.45).toFixed(2)}'/>`;
      // a small pale core, so each glow looks lit from inside
      if (rnd() < 0.6) c += `<ellipse cx='${cx.toFixed(1)}' cy='${cy.toFixed(1)}' rx='${(rx * 0.4).toFixed(1)}' ry='${(ry * 0.4).toFixed(1)}' ${tr} fill='#fff' fill-opacity='${(0.3 + rnd() * 0.3).toFixed(2)}'/>`;
    }
    const blur = Math.max(1, h * 0.06).toFixed(1);
    return `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='${w}' height='${h}'><defs><filter id='b' x='-40%' y='-40%' width='180%' height='180%'><feGaussianBlur stdDeviation='${blur}'/></filter></defs><g filter='url(#b)'>${c}</g></svg>`)}")`;
  }
  const TAB_COLOURS = {
    hw: ['#22A35A', '#14A38B', '#0EA5B7', '#2F86D6', '#7C5CE0', '#C850C0', '#E0922B', '#C9A227', '#6FAE2E', '#129C9C', '#3B9AE0', '#B8860B', '#4CAF7A', '#8E6CEF'],
    sec: ['#E11D48', '#F97316', '#F59E0B', '#D946EF', '#8B5CF6', '#6366F1', '#EF4444', '#EC4899', '#FB7185', '#C084FC', '#F43F5E', '#FBBF24']};
  function labTabs() {
    const set = PAGE === '/hardware' ? 'hw' : ['/ctf', '/secmine', '/security'].includes(PAGE) ? 'sec' : null;
    if (!set) return;
    document.body.classList.add('dz-tabs-' + set);
    document.querySelectorAll('.tabs a, .tabs [role=tab]').forEach((t, i) => {
      const c = TAB_COLOURS[set][i % TAB_COLOURS[set].length];
      t.classList.add('dz-spk');
      t.style.setProperty('--tc', c);
      t.style.setProperty('--spk', speckle(c, 70, 34, 16, i + 3));
    });
  }
  function barSpeckles() {
    const b = document.getElementById('dzLabs'); if (!b) return;
    [['.dz-dash', '#8A4418', 1], ['.dz-sec', '#FF6B76', 2], ['.dz-hw', '#F2C94C', 3], ['.dz-tut', '#A99BFF', 5], ['.dz-idx', '#9FB0FF', 4]].forEach(([q, c, k]) =>
      b.querySelectorAll(q).forEach(e => e.style.setProperty('--spk', speckle(c, 90, 40, 22, k))));
  }



  /* ---------------- five hidden playlists, just for fun ---------------- */
  const EGGS = [
    {id: '1d1DQAE953tq9RSJ2b0o43', hint: 'Old-school cheat code'},
    {id: '4GNig9GzMzsh5ItuWJI9ej', hint: 'You typed the magic word'},
    {id: '6kXw1XMAm9uupkxdfRgDrg', hint: 'You asked the helper nicely'},
    {id: '7jcdKw7AkkmQSRQoVXkzEf', hint: 'Elite numbers'},
    {id: '0zCLGJJJEpFPdtKnH9tmSP', hint: 'Lights off, music on'}];
  DZ.egg = n => {
    const e = EGGS[n]; if (!e) return;
    let found = []; try { found = JSON.parse(localStorage.getItem('deezai-eggs') || '[]'); } catch (x) {}
    if (!found.includes(n)) { found.push(n); try { localStorage.setItem('deezai-eggs', JSON.stringify(found)); } catch (x) {} }
    document.getElementById('dzEgg') && document.getElementById('dzEgg').remove();
    const box = mk('div', {id: 'dzEgg', role: 'dialog', 'aria-label': 'Hidden playlist found'},
      mk('div', {class: 'dzegg-disc', 'aria-hidden': 'true'}),
      mk('div', {}, mk('b', {}, `🎶 Hidden playlist ${n + 1} of 5`), mk('div', {}, e.hint + '.'),
        mk('div', {class: 'dzegg-n'}, `${found.length} of 5 found` + (found.length === 5 ? ' — all of them! 🏆' : '')),
        mk('div', {class: 'dzegg-row'}, mk('a', {href: 'https://open.spotify.com/playlist/' + e.id, target: '_blank', rel: 'noopener noreferrer'}, 'Play it on Spotify ↗'),
          mk('button', {type: 'button', onclick: () => box.remove()}, 'Close'))));
    document.body.append(box); setTimeout(() => box.isConnected && box.remove(), 20000);
  };
  function eggs() {
    if (MINI) return;
    const typing = t => t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable);
    // 1: the old cheat code  ↑ ↑ ↓ ↓ ← → ← → B A
    const KON = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a']; let ki = 0;
    // 2: type the app's name anywhere that is not a text box
    let word = '';
    addEventListener('keydown', e => {
      const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
      ki = k === KON[ki] ? ki + 1 : (k === KON[0] ? 1 : 0); if (ki === KON.length) { ki = 0; DZ.egg(0); }
      if (typing(e.target) || e.key.length !== 1) return;
      word = (word + k).slice(-6); if (word === 'deezai') { word = ''; DZ.egg(1); }
    });
    // 4: 1337 in any number or text box
    addEventListener('input', e => { if (typing(e.target) && String(e.target.value).trim() === '1337') DZ.egg(3); });
    // 5: flip dark mode on and off three times in ten seconds
    let flips = [];
    new MutationObserver(() => { const now = Date.now(); flips = flips.filter(t => now - t < 10000).concat(now); if (flips.length >= 6) { flips = []; DZ.egg(4); } })
      .observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
  }
  // 3: ask any helper to play some music
  DZ.eggAsk = q => /\b(play (me )?(some )?(music|a song|a tune)|drop the beat|dj mode)\b/i.test(q || '') ? (DZ.egg(2), true) : false;
  /* ---------------- one helper conversation, shared by every helper window and tab ---------------- */
  // Kept in this browser (localStorage) so the full window, the dashboard and every lab page show the same chat.
  // Cleared by Clear in any helper, and when you sign out.
  const CHAT_KEY = 'deezai-helper-chat';
  DZ.chatLoad = () => { try { const m = JSON.parse(localStorage.getItem(CHAT_KEY) || '[]'); return Array.isArray(m) ? m : []; } catch (e) { return []; } };
  DZ.chatSave = m => { try { localStorage.setItem(CHAT_KEY, JSON.stringify(m.filter(x => !x.wait).slice(-60))); } catch (e) {} };
  DZ.chatAdd = x => { const m = DZ.chatLoad(); m.push(x); DZ.chatSave(m); };
  DZ.chatClear = () => { try { localStorage.removeItem(CHAT_KEY); } catch (e) {} };
  DZ.onChat = fn => addEventListener('storage', e => { if (e.key === CHAT_KEY) fn(DZ.chatLoad()); });

  /* ---------------- the helper on every page (the dashboard has its own) ---------------- */
  const SPIRAL = '<svg viewBox="-14 -14 128 128" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false"><circle cx="50" cy="50" r="64" fill="#16606B"/><path d="M63.2 28.3 L63.1 28.4 L63.0 28.5 L62.9 28.6 L62.8 28.7 L62.7 28.8 L62.6 28.9 L62.5 29.0 L62.4 29.1 L62.3 29.2 L62.3 29.3 L62.2 29.5 L62.1 29.6 L62.0 29.7 L61.9 29.8 L61.8 29.9 L61.8 30.1 L61.7 30.2 L61.6 30.4 L61.5 30.5 L61.5 30.6 L61.4 30.8 L61.4 30.9 L61.3 31.1 L61.3 31.2 L61.2 31.4 L61.2 31.5 L61.1 31.7 L61.1 31.9 L61.1 32.0 L61.0 32.2 L61.0 32.4 L61.0 32.5 L61.0 32.7 L60.9 32.9 L60.9 33.1 L60.9 33.2 L60.9 33.4 L60.9 33.6 L60.9 33.8 L61.0 33.9 L61.0 34.1 L61.0 34.3 L61.0 34.5 L61.0 34.7 L61.1 34.9 L61.1 35.1 L61.2 35.2 L61.2 35.4 L61.3 35.6 L61.3 35.8 L61.4 36.0 L61.5 36.2 L61.5 36.4 L61.6 36.5 L61.7 36.7 L61.8 36.9 L61.9 37.1 L62.0 37.3 L62.1 37.5 L62.2 37.6 L62.3 37.8 L62.5 38.0 L62.6 38.2 L62.7 38.3 L62.9 38.5 L63.0 38.7 L63.2 38.8 L63.3 39.0 L63.5 39.2 L63.6 39.3 L63.8 39.5 L64.0 39.6 L64.2 39.8 L64.3 39.9 L64.5 40.1 L64.7 40.2 L64.9 40.3 L65.1 40.5 L65.3 40.6 L65.6 40.7 L65.8 40.8 L66.0 41.0 L66.2 41.1 L66.5 41.2 L66.7 41.3 L66.9 41.4 L67.2 41.4 L67.4 41.5 L67.7 41.6 L67.9 41.7 L68.2 41.7 L68.5 41.8 L68.7 41.9 L69.0 41.9 L69.3 41.9 L69.5 42.0 L69.8 42.0 L70.1 42.0 L70.4 42.0 L70.7 42.0 L71.0 42.0 L71.2 42.0 L71.5 42.0 L71.8 42.0 L72.1 42.0 L72.4 41.9 L72.7 41.9 L73.0 41.8 L73.3 41.8 L73.6 41.7 L73.9 41.6 L74.2 41.6 L74.5 41.5 L74.8 41.4 L75.1 41.3 L75.4 41.1 L75.7 41.0 L76.0 40.9 L76.3 40.8 L76.6 40.6 L76.9 40.4 L77.2 40.3 L77.5 40.1 L77.8 39.9 L78.1 39.7 L78.4 39.5 L78.7 39.3 L78.9 39.1 L79.2 38.9 L79.5 38.6 L79.8 38.4 L80.0 38.1 L80.3 37.9 L80.5 37.6 L80.8 37.3 L81.0 37.1 L81.3 36.8 L81.5 36.5 L81.7 36.2 L81.9 35.8 L82.2 35.5 L82.4 35.2 L82.6 34.8 L82.8 34.5 L83.0 34.1 L83.1 33.8 L83.3 33.4 L83.5 33.0 L83.6 32.7 L83.8 32.3 L83.9 31.9 L84.1 31.5 L84.2 31.1 L84.3 30.6 L84.4 30.2 L84.5 29.8 L84.6 29.4 L84.7 28.9 L84.7 28.5 L84.8 28.0 L84.8 27.6 L84.9 27.1 L84.9 26.7 L84.9 26.2 L84.9 25.7 L84.9 25.3 L84.9 24.8 L84.8 24.3 L84.8 23.8 L84.7 23.4 L84.6 22.9 L84.5 22.4 L84.4 21.9 L84.3 21.4 L84.2 20.9 L84.1 20.4 L83.9 20.0 L83.8 19.5 L83.6 19.0 L83.4 18.5 L83.2 18.0 L83.0 17.5 L82.7 17.0 L82.5 16.6 L82.2 16.1 L82.0 15.6 L81.7 15.1 L81.4 14.7 L81.1 14.2 L80.8 13.7 L80.4 13.3 L80.1 12.8 L79.7 12.4 L79.3 12.0 L78.9 11.5 L78.5 11.1 L78.1 10.7 L77.6 10.3 L77.2 9.9 L76.7 9.5 L76.3 9.1 L75.8 8.7 L75.3 8.3 L74.8 8.0 L74.2 7.6 L73.7 7.3 L73.1 7.0 L72.6 6.6 L72.0 6.3 L71.4 6.1 L70.8 5.8 L70.2 5.5 L69.6 5.3 L68.9 5.0 L68.3 4.8 L67.7 4.6 L67.0 4.4 L66.3 4.2 L65.6 4.0 L64.9 3.9 L64.2 3.7 L63.5 3.6 L62.8 3.5 L62.1 3.4 L61.4 3.4 L60.6 3.3 L59.9 3.3 L59.1 3.3 L58.4 3.3 L57.6 3.3 L56.8 3.3 L56.1 3.4 L55.3 3.5 L54.5 3.6 L53.7 3.7 L53.0 3.9 L52.2 4.0 L51.4 4.2 L50.6 4.4 L49.8 4.6 L49.0 4.9 L48.2 5.1 L47.4 5.4 L46.6 5.7 L45.9 6.1 L45.1 6.4 L44.3 6.8 L43.5 7.2 L42.7 7.6 L42.0 8.1 L41.2 8.5 L40.5 9.0 L39.7 9.5 L39.0 10.1 L38.2 10.6 L37.5 11.2 L36.8 11.8 L36.1 12.4 L35.4 13.1 L34.7 13.7 L34.0 14.4 L33.4 15.1 L32.7 15.9 L32.1 16.6 L31.4 17.4 L30.8 18.2 L30.2 19.0 L29.7 19.8 L29.1 20.7 L28.6 21.6 L28.0 22.4 L27.5 23.4 L27.0 24.3 L26.6 25.2 L26.1 26.2 L25.7 27.2 L25.3 28.2 L24.9 29.2 L24.5 30.3 L24.2 31.3 L23.9 32.4 L23.6 33.5 L23.3 34.6 L23.1 35.7 L22.9 36.9 L22.7 38.0 L22.5 39.2 L22.4 40.4 L22.3 41.5 L22.2 42.7 L22.2 43.9 L22.2 45.2 L22.2 46.4 L22.2 47.6 L22.3 48.9 L22.4 50.1 L22.5 51.4 L22.7 52.6 L22.9 53.9 L23.1 55.2" fill="none" stroke="#fff" stroke-width="7.65" stroke-linecap="round"/><path d="M26.3 53.4 L34.1 72.1 L25.8 69.5 L26.0 96.6 L15.0 70.0 L23.1 72.6 L19.7 54.2Z" fill="#FECC02" stroke="#FECC02" stroke-width="2" stroke-linejoin="round"/></svg>';   // the helper's mark: spiral and yellow bolt, as on the dashboard
  // A small floating helper: same answers as the dashboard's, told which page you are on. The conversation follows you
  // from page to page in this browser tab only (sessionStorage).
  function helperEverywhere() {
    if (MINI || PAGE === '/' || PAGE === '/outputs' || Q.get('win') || Q.get('only') || document.getElementById('dzHelp')) return;
    const HDR = Object.assign({'Content-Type': 'application/json', 'X-AIW-Token': '__AIW_TOKEN__'}, KEY ? {'X-Key': KEY} : {});
    try { const st = sessionStorage.getItem('deezai-sec'); if (st) HDR['X-Sec'] = st; } catch (e) {}     // Security lab answers only when it is unlocked
    const OK = 'deezai-helper-open';
    const load = DZ.chatLoad, keep = DZ.chatSave;
    const go = url => { const [p, a] = url.split('#'); if (p === PAGE && a) { location.hash = a; const t = document.getElementById(a) || document.getElementById('p-' + a); t && t.scrollIntoView({behavior: 'smooth'}); return; }
      location.href = withK(p) + (a ? '#' + a : ''); };
    const chat = mk('div', {class: 'dzh-chat', 'aria-live': 'polite'});
    const bubble = m => m.me ? mk('div', {class: 'dzh-me'}, m.text)
      : mk('div', {class: 'dzh-bot'}, m.text, (m.links || []).length ? mk('div', {class: 'dzh-links'}, ...m.links.map(l => mk('button', {type: 'button', onclick: () => go(l.url)}, 'Go to ' + l.title + ' ›'))) : null,
          m.by ? mk('small', {}, /^Built in/.test(m.by) ? 'Built-in answer' : m.by === 'DeezAI map' ? "From DeezAI's map of its pages" : m.by === 'DeezAI settings' ? "From DeezAI's settings" : 'Answered by ' + m.by) : null);
    let msgs = load();
    const draw = () => { chat.replaceChildren(...(msgs.length ? msgs.map(bubble) : [mk('div', {class: 'dzh-bot'}, `Ask me about ${PAGES[PAGE] || 'this page'} or anything in DeezAI, e.g. "where is the firewall lab?" or "what is Suricata?"`)])); chat.scrollTop = chat.scrollHeight; };
    const who = mk('div', {class: 'dzh-who'}, 'Helper: …');
    const input = mk('input', {type: 'text', placeholder: 'Ask about this page or anything in DeezAI', 'aria-label': 'Ask the helper', autocomplete: 'off'});
    const form = mk('form', {class: 'dzh-form', onsubmit: async e => { e.preventDefault(); const q = input.value.trim(); if (!q) return; input.value = '';
      if (DZ.eggAsk(q)) { msgs.push({me: 1, text: q}); msgs.push({text: '🎶 You found a hidden playlist. Look at the corner of the screen.', by: 'DeezAI map'}); keep(msgs); draw(); return; }
      msgs.push({me: 1, text: q}); msgs.push({text: 'Thinking…', wait: 1}); draw();
      let r; try { r = await (await fetch(withK('/api/ask'), {method: 'POST', headers: HDR, body: JSON.stringify({q, page: PAGE})})).json(); } catch (x) { r = {answer: 'DeezAI did not answer. Is it still running?'}; }
      msgs = msgs.filter(m => !m.wait); msgs.push({text: (r.answer || r.message || 'No answer.') + (r.note && /\(backup\)/.test(r.who || '') ? '\n\n⚠ ' + r.note : ''), by: r.who || 'Built in', links: r.links || []}); keep(msgs); draw(); }},
      input, mk('button', {type: 'submit'}, 'Ask'));
    const panel = mk('section', {id: 'dzHelp', role: 'dialog', 'aria-label': 'Ask the helper', hidden: ''},
      mk('div', {class: 'dzh-head'}, (() => { const o = mk('span', {class: 'dzh-orb'}); o.innerHTML = SPIRAL; return o; })(), mk('b', {}, 'Ask the helper'),
        mk('a', {href: withK('/?only=helper'), target: '_blank', rel: 'opener', title: 'Open the helper in a full window'}, 'Full window ↗'),
        mk('button', {type: 'button', class: 'dzh-close', 'aria-label': 'Close the helper', onclick: () => toggle(false)}, '✕ Close')),
      who, chat, form,
      mk('div', {class: 'dzh-foot'}, mk('button', {type: 'button', onclick: () => { msgs = []; DZ.chatClear(); draw(); }}, 'Clear'),
        mk('a', {href: withK('/index'), title: 'Look up a word, a diagram or a code snippet in the Index (A to Z)',
          onclick: e => { const q = input.value.trim(); if (q) e.currentTarget.href = withK('/index?q=' + encodeURIComponent(q.slice(0, 80))); }}, 'Look it up in the Index'),
        mk('a', {href: withK('/#brain')}, "Change the helper's AI")));
    const btn = mk('button', {type: 'button', id: 'dzHelpBtn', 'aria-expanded': 'false', 'aria-controls': 'dzHelp', 'aria-label': 'Ask the helper', title: 'Ask the helper', onclick: () => toggle(panel.hidden)});
    btn.innerHTML = SPIRAL;
    function toggle(on) { panel.hidden = !on; btn.setAttribute('aria-expanded', String(on)); try { sessionStorage.setItem(OK, on ? '1' : ''); } catch (e) {}
      if (on) { draw(); setTimeout(() => input.focus(), 30); whoami(); } }
    async function whoami() { try { const b = await (await fetch(withK('/api/brain'), {headers: HDR})).json(), P = b.providers || {};
      const model = b.provider === 'ollama' && b.ollama_using ? b.ollama_using : b.model;
      who.textContent = 'Helper: ' + (b.provider === 'builtin' ? 'built-in answers' : (P[b.provider] || {}).name + (model ? ' · ' + model : '') + ((P[b.provider] || {}).where === 'cloud' ? ' (cloud)' : ' (on this computer)'));
    } catch (e) { who.textContent = 'Helper'; } }
    panel.addEventListener('keydown', e => { if (e.key === 'Escape') toggle(false); });
    document.body.append(panel, btn);
    DZ.onChat(m => { msgs = m; if (!panel.hidden) draw(); });          // a question asked in another helper window shows here too
    try { if (sessionStorage.getItem(OK)) toggle(true); } catch (e) {}
  }
  function start() {
    mo.observe(document.body, {subtree: true, childList: true, characterData: true});
    scan(document.body);
    deep(); new MutationObserver(deep).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
    document.body.classList.add('dz-p-' + (PAGE.replace(/\W/g, '') || 'dash'));
    labBar(); barSpeckles(); labTabs(); spectrum(); buildDock(); winMode(); popButtons(); applyMoved(); favourites(); fullAgain(); folds(); helperEverywhere(); eggs();
    if (KEY) document.querySelectorAll('a[href^="/"]:not([href*="k="])').forEach(a => { if (!a.classList.contains('dz-nok')) a.setAttribute('href', withK(a.getAttribute('href').split('#')[0]) + (a.getAttribute('href').includes('#') ? '#' + a.getAttribute('href').split('#')[1] : '')); });
  }
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', start) : start();
  /* The Index opens at once (#102): when the mouse rests on a link to it (the lab bar's Index button, menus), Chrome and Edge
     prerender it in the background. Only the Index: it changes nothing when loaded. Other browsers ignore the rule. */
  try {
    if (PAGE !== '/index' && HTMLScriptElement.supports && HTMLScriptElement.supports('speculationrules')) {
      const s = document.createElement('script'); s.type = 'speculationrules'; s.nonce = NONCE;
      s.textContent = JSON.stringify({prerender: [{where: {href_matches: {pathname: '/index'}}, eagerness: 'moderate'}]});
      document.head.append(s);
    }
  } catch (e) {}
})();

/* ---------------- screensaver: tennis from the old days ----------------
   After a few minutes without use, a CRT-green screen with two yellow bats about an inch from each side and a yellow ball.
   The machine plays both sides at random; a person can join either side (left: W and S, right: arrow keys, or drag up and
   down on that half of the screen). Scrolling (or M, or the Players button) shows the ways to play: automatic, one player on
   the left or right against the machine, or two players. Esc or "Back to DeezAI" closes it. Settings are kept in this
   browser only. It can also be started from the ⏻ button in the bottom bar. */
(function () {
  if (window.DZSaver) return;
  const P = location.pathname, Q = new URLSearchParams(location.search);
  if (P === '/signin' || P === '/mini' || P === '/share' || Q.get('win')) return;      // not on sign-in, mini window, share or pop-outs
  const KEY = 'dz-saver-min', reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const get = () => { try { const v = localStorage.getItem(KEY); return v === null ? (reduced ? 0 : 5) : +v; } catch (e) { return 5; } };
  const LAST = 'dz-saver-last';                              // the wait to go back to when it is switched on again
  const set = v => { try { localStorage.setItem(KEY, String(v)); if (v > 0) localStorage.setItem(LAST, String(v)); } catch (e) {} };
  const lastOn = () => { try { return +localStorage.getItem(LAST) || 5; } catch (e) { return 5; } };
  let last = Date.now(), on = false, raf = 0, el = null;
  const S = window.DZSaver = {start: m => start(m), stop: () => stop(), minutes: get, setMinutes: v => set(v), lastOn, mode: m => setMode(m)};

  ['pointermove', 'pointerdown', 'keydown', 'wheel', 'touchstart', 'scroll'].forEach(t => addEventListener(t, () => { if (!on) last = Date.now(); }, {passive: true, capture: true}));
  addEventListener('keydown', e => { if (!on && e.altKey && e.shiftKey && (e.key === 'T' || e.key === 't')) { e.preventDefault(); start(); } });
  setInterval(() => { const m = get(); if (!on && m > 0 && !document.hidden && Date.now() - last > m * 60000) start(); }, 5000);

  // the game
  const G = {w: 0, h: 0, inset: 96, len: 144, thick: 14, r: 9, ball: null, bats: null, score: [0, 0], server: 0, pause: 0, keys: {}, mode: 'auto'};
  // the ways to play, with the key that picks each one
  const MODES = [
    {id: 'auto', key: 'A', name: 'Automatic', how: 'The machine plays both sides (anyone can join in)'},
    {id: 'left', key: 'L', name: '1 player, left side', how: 'You on the left: W/S or ↑/↓ · the machine on the right'},
    {id: 'right', key: 'R', name: '1 player, right side', how: 'You on the right: ↑/↓ or W/S · the machine on the left'},
    {id: 'two', key: '2', name: '2 players', how: 'Left: W and S · Right: ↑ and ↓'}];
  const mine = side => (G.mode === 'left' && side === 0) || (G.mode === 'right' && side === 1);        // the one-player side
  const machineOnly = side => (G.mode === 'left' && side === 1) || (G.mode === 'right' && side === 0);
  function size(c) {
    const d = Math.min(devicePixelRatio || 1, 2);
    G.w = innerWidth; G.h = innerHeight; c.width = G.w * d; c.height = G.h * d; c.getContext('2d').setTransform(d, 0, 0, d, 0, 0);
    G.inset = Math.min(96, Math.max(24, G.w * 0.08));         // about an inch from each side (96 CSS px), less on a phone
    G.len = Math.min(144, Math.max(60, G.h * 0.22));          // about an inch and a half long
    G.thick = Math.max(8, Math.min(14, G.w * 0.012)); G.r = Math.max(6, Math.min(10, G.w * 0.008));
  }
  function bat(side) { return {y: G.h / 2, human: false, seen: 0, err: 0, side}; }
  function serve() {
    const s = G.server, dir = s === 0 ? 1 : -1, b = G.bats[s];
    const speed = G.w / 2.4;
    const ang = (Math.random() - 0.5) * 0.9;
    G.ball = {x: s === 0 ? G.inset + G.thick + G.r + 2 : G.w - G.inset - G.thick - G.r - 2, y: b.y, vx: dir * speed * Math.cos(ang), vy: speed * Math.sin(ang), speed};
    G.bats.forEach(x => { x.err = (Math.random() - 0.5) * G.len * (0.4 + Math.random() * 1.1); });   // each rally the machine aims a bit differently
    G.pause = 0.7;
  }
  function reset() { G.bats = [bat(0), bat(1)]; G.score = [0, 0]; G.server = Math.random() < 0.5 ? 0 : 1;
    G.bats.forEach(b => { b.human = G.mode === 'two' || mine(b.side); }); serve(); }
  function machine(b, dt) {
    const ball = G.ball, coming = (b.side === 0 && ball.vx < 0) || (b.side === 1 && ball.vx > 0);
    let target = G.h / 2;
    if (coming) {                                             // follow the ball, a little late and a little off: it can miss
      target = ball.y + b.err * Math.min(1, Math.abs((b.side === 0 ? ball.x - G.inset : G.w - G.inset - ball.x) / G.w) * 3);
    }
    const max = G.h * (coming ? 0.9 : 0.4) * dt, d = target - b.y;
    b.y += Math.max(-max, Math.min(max, d));
  }
  function step(dt) {
    const ball = G.ball, now = Date.now();
    G.bats.forEach(b => {
      if (G.mode === 'auto' && b.human && now - b.seen > 20000) b.human = false;   // in Automatic, a player who walks away hands back
      let up = b.side === 0 ? G.keys.w : G.keys.ArrowUp, down = b.side === 0 ? G.keys.s : G.keys.ArrowDown;
      if (mine(b.side)) { up = G.keys.w || G.keys.ArrowUp; down = G.keys.s || G.keys.ArrowDown; }   // one player: either set of keys
      if (machineOnly(b.side)) up = down = false;
      if (up || down) { b.human = true; b.seen = now; b.y += (down ? 1 : -1) * G.h * 1.1 * dt; }
      else if (!b.human) machine(b, dt);
      b.y = Math.max(G.len / 2, Math.min(G.h - G.len / 2, b.y));
    });
    if (G.pause > 0) { G.pause -= dt; const sb = G.bats[G.server]; ball.y = sb.y; return; }
    ball.x += ball.vx * dt; ball.y += ball.vy * dt;
    if (ball.y < G.r) { ball.y = G.r; ball.vy = Math.abs(ball.vy); }
    if (ball.y > G.h - G.r) { ball.y = G.h - G.r; ball.vy = -Math.abs(ball.vy); }
    for (const b of G.bats) {
      const face = b.side === 0 ? G.inset + G.thick : G.w - G.inset - G.thick;
      const hit = b.side === 0 ? ball.vx < 0 && ball.x - G.r <= face && ball.x - G.r >= face - G.thick - 12
                               : ball.vx > 0 && ball.x + G.r >= face && ball.x + G.r <= face + G.thick + 12;
      if (hit && Math.abs(ball.y - b.y) <= G.len / 2 + G.r) {
        const off = (ball.y - b.y) / (G.len / 2), ang = off * 0.95;     // hit near the end of the bat for a sharper angle
        ball.speed = Math.min(ball.speed * 1.05, G.w * 1.3);
        const dir = b.side === 0 ? 1 : -1;
        ball.vx = dir * ball.speed * Math.cos(ang); ball.vy = ball.speed * Math.sin(ang);
        ball.x = b.side === 0 ? face + G.r : face - G.r;
        G.bats.forEach(x => { x.err = (Math.random() - 0.5) * G.len * (0.4 + Math.random() * 1.2); });
      }
    }
    if (ball.x < -G.r * 2 || ball.x > G.w + G.r * 2) {        // a point: the one who missed serves next
      const winner = ball.x < 0 ? 1 : 0;
      G.score[winner]++;
      if (G.score[winner] >= 11 && G.score[winner] - G.score[1 - winner] >= 2) G.score = [0, 0];
      G.server = 1 - winner; serve();
    }
  }
  function draw(ctx) {
    const {w, h} = G;
    ctx.fillStyle = '#020a04'; ctx.fillRect(0, 0, w, h);
    const g = ctx.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.1, w / 2, h / 2, Math.max(w, h) * 0.75);
    g.addColorStop(0, 'rgba(40,140,60,0.30)'); g.addColorStop(1, 'rgba(0,0,0,0.85)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = 'rgba(90,255,120,0.55)'; ctx.lineWidth = 3; ctx.setLineDash([14, 14]);
    ctx.beginPath(); ctx.moveTo(w / 2, 0); ctx.lineTo(w / 2, h); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = 'rgba(110,255,140,0.9)'; ctx.font = `bold ${Math.round(Math.min(64, h * 0.09))}px ui-monospace, Consolas, monospace`;
    ctx.textAlign = 'center'; ctx.shadowColor = '#3CFF6A'; ctx.shadowBlur = 12;
    ctx.fillText(String(G.score[0]), w / 2 - w * 0.12, h * 0.13); ctx.fillText(String(G.score[1]), w / 2 + w * 0.12, h * 0.13);
    ctx.font = `600 ${Math.round(Math.min(16, h * 0.025))}px ui-monospace, Consolas, monospace`;
    const who = i => G.mode === 'two' ? 'PLAYER ' + (i + 1) : G.bats[i].human ? 'YOU' : 'MACHINE';
    ctx.fillText(who(0), w / 2 - w * 0.12, h * 0.13 + 26); ctx.fillText(who(1), w / 2 + w * 0.12, h * 0.13 + 26);
    ctx.fillStyle = '#FECC02'; ctx.shadowColor = '#FECC02'; ctx.shadowBlur = 16;
    ctx.fillRect(G.inset, G.bats[0].y - G.len / 2, G.thick, G.len);
    ctx.fillRect(w - G.inset - G.thick, G.bats[1].y - G.len / 2, G.thick, G.len);
    ctx.beginPath(); ctx.arc(G.ball.x, G.ball.y, G.r, 0, Math.PI * 2); ctx.fill();
    ctx.shadowBlur = 0;
    ctx.fillStyle = 'rgba(0,0,0,0.22)';                       // scan lines, like an old monitor
    for (let y = 0; y < h; y += 3) ctx.fillRect(0, y, w, 1);
  }
  // the Players panel: shown by scrolling, M or the Players button; hides itself after a few seconds without use
  let modesBox = null, modesT = 0;
  function showModes(show) {
    if (!modesBox) return; clearTimeout(modesT);
    modesBox.hidden = !show; if (!show) return;
    modesBox.querySelectorAll('button[data-mode]').forEach(b => { const cur = b.dataset.mode === G.mode; b.setAttribute('aria-pressed', String(cur)); b.style.background = cur ? '#FECC02' : '#021a08'; b.style.color = cur ? '#00205B' : '#7CFF95'; });
    if (!modesBox.contains(document.activeElement)) modesT = setTimeout(() => showModes(false), 6000);
  }
  function setMode(m) {
    if (!MODES.some(x => x.id === m)) return;
    G.mode = m; G.keys = {}; if (on) reset();
    if (on) { showModes(false); const n = MODES.find(x => x.id === m); flash(n.name + ' · ' + n.how); }
  }
  let flashT = 0;
  function flash(t) { const f = el && el.querySelector('[data-flash]'); if (!f) return; f.textContent = t; f.style.opacity = '1'; clearTimeout(flashT); flashT = setTimeout(() => { f.style.opacity = '0'; }, 3500); }
  function modesPanel() {
    const box = document.createElement('div'); box.hidden = true; box.setAttribute('role', 'group'); box.setAttribute('aria-label', 'Choose how to play');
    box.style.cssText = 'position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:min(440px,calc(100% - 24px));display:flex;flex-direction:column;gap:8px;padding:14px;cursor:default;font:600 14px ui-monospace,Consolas,monospace;color:#7CFF95;background:rgba(0,16,5,.92);border:2px solid #2E8B45;border-radius:14px;box-shadow:0 0 30px rgba(60,255,106,.25)';
    const h = document.createElement('div'); h.textContent = 'How do you want to play?'; h.style.cssText = 'font-size:16px;text-align:center;margin-bottom:2px';
    box.append(h);
    MODES.forEach(m => {
      const b = document.createElement('button'); b.type = 'button'; b.dataset.mode = m.id;
      b.style.cssText = 'display:flex;gap:12px;align-items:center;text-align:left;padding:9px 12px;border:1px solid #2E8B45;border-radius:10px;font:inherit;cursor:pointer';
      const k = document.createElement('kbd'); k.textContent = m.key; k.style.cssText = 'min-width:28px;height:28px;display:inline-flex;align-items:center;justify-content:center;border-radius:6px;border:2px solid currentColor;font:800 15px ui-monospace,Consolas,monospace';
      const t = document.createElement('span'); t.textContent = m.name; const s = document.createElement('small'); s.textContent = m.how; s.style.cssText = 'display:block;font-weight:500;opacity:.85;font-size:12px';
      t.append(s); b.append(k, t); b.setAttribute('aria-label', `${m.name} (key ${m.key}). ${m.how}`);
      b.onclick = () => setMode(m.id); box.append(b);
    });
    const foot = document.createElement('div'); foot.textContent = 'Press a key, or click. Esc hides this.'; foot.style.cssText = 'font-size:12px;text-align:center;opacity:.8';
    box.append(foot);
    box.addEventListener('pointerenter', () => clearTimeout(modesT));
    box.addEventListener('pointerleave', () => { modesT = setTimeout(() => showModes(false), 6000); });
    return box;
  }
  function start(mode) {
    if (on) return; on = true; G.mode = MODES.some(x => x.id === mode) ? mode : 'auto';
    el = document.createElement('div');
    el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-label', 'Screensaver: tennis. Esc to close.');
    el.style.cssText = 'position:fixed;inset:0;z-index:2147483000;background:#020a04;cursor:none;touch-action:none;opacity:0;transition:opacity .8s';
    const c = document.createElement('canvas'); c.style.cssText = 'display:block;width:100%;height:100%';
    const bar = document.createElement('div');
    bar.style.cssText = 'position:absolute;left:50%;bottom:14px;transform:translateX(-50%);max-width:calc(100% - 20px);flex-wrap:wrap;justify-content:center;display:flex;gap:10px;align-items:center;font:600 13px ui-monospace,Consolas,monospace;color:#7CFF95;background:rgba(0,20,6,.75);border:1px solid #2E8B45;border-radius:10px;padding:6px 10px;cursor:default';
    const hint = document.createElement('span'); hint.textContent = innerWidth < 600 ? 'Drag a side to play' : 'Scroll or press M to choose 1 or 2 players';
    const players = document.createElement('button'); players.type = 'button'; players.textContent = 'Players (M)';
    players.style.cssText = 'background:#021a08;color:#7CFF95;border:1px solid #2E8B45;border-radius:6px;padding:5px 10px;font:inherit;cursor:pointer';
    players.onclick = () => { showModes(modesBox.hidden); if (!modesBox.hidden) modesBox.querySelector('[aria-pressed=true]').focus(); };
    const sel = document.createElement('select'); sel.setAttribute('aria-label', 'Start the screensaver after');
    sel.style.cssText = 'background:#021a08;color:#7CFF95;border:1px solid #2E8B45;border-radius:6px;font:inherit';
    [[2, 'after 2 min'], [5, 'after 5 min'], [10, 'after 10 min'], [15, 'after 15 min'], [0, 'never (off)']].forEach(([v, t]) => { const o = document.createElement('option'); o.value = v; o.textContent = 'Screensaver ' + t; if (v === get()) o.selected = true; sel.append(o); });
    sel.onchange = () => set(+sel.value);
    const back = document.createElement('button'); back.type = 'button'; back.textContent = 'Back to DeezAI (Esc)';
    back.style.cssText = 'background:#FECC02;color:#00205B;border:0;border-radius:6px;padding:5px 10px;font:inherit;font-weight:800;cursor:pointer';
    back.onclick = stop;
    const fl = document.createElement('div'); fl.dataset.flash = ''; fl.setAttribute('aria-live', 'polite');
    fl.style.cssText = 'position:absolute;left:50%;top:22%;transform:translateX(-50%);max-width:calc(100% - 24px);text-align:center;font:700 15px ui-monospace,Consolas,monospace;color:#FECC02;text-shadow:0 0 10px #FECC02;opacity:0;transition:opacity .6s;pointer-events:none';
    modesBox = modesPanel();
    bar.append(hint, players, sel, back); el.append(c, fl, modesBox, bar); document.body.append(el);
    // scrolling (a mouse wheel or two fingers on a touchpad) brings up the ways to play
    el.addEventListener('wheel', e => { e.preventDefault(); el.style.cursor = 'default'; showModes(true); }, {passive: false});
    bar.addEventListener('pointermove', () => { el.style.cursor = 'default'; });
    requestAnimationFrame(() => { el.style.opacity = '1'; });
    size(c); reset(); if (G.mode !== 'auto') flash(MODES.find(x => x.id === G.mode).how);
    const ctx = c.getContext('2d'); let t0 = performance.now();
    const loop = t => { const dt = Math.min(0.05, (t - t0) / 1000); t0 = t; step(dt); draw(ctx); raf = requestAnimationFrame(loop); };
    raf = requestAnimationFrame(loop);
    S._resize = () => size(c); addEventListener('resize', S._resize);
    S._key = e => {
      if (e.key === 'Escape') { e.preventDefault(); if (modesBox && !modesBox.hidden) showModes(false); else stop(); return; }
      if (e.type === 'keydown' && !e.ctrlKey && !e.metaKey && !e.altKey) {
        const k = e.key.toUpperCase();
        if (k === 'M') { e.preventDefault(); showModes(modesBox.hidden); return; }
        const m = MODES.find(x => x.key === k); if (m) { e.preventDefault(); setMode(m.id); return; }
      }
      if (['w', 'W', 's', 'S', 'ArrowUp', 'ArrowDown'].includes(e.key)) { e.preventDefault(); G.keys[e.key.length === 1 ? e.key.toLowerCase() : e.key] = e.type === 'keydown'; }
    };
    addEventListener('keydown', S._key, true); addEventListener('keyup', S._key, true);
    c.addEventListener('pointerdown', e => { c.setPointerCapture(e.pointerId); move(e); });
    c.addEventListener('pointermove', e => { if (e.buttons || e.pointerType === 'touch') move(e); else el.style.cursor = 'default'; });
    function move(e) {                                         // one player: drag anywhere moves your bat; otherwise the half you touch
      const side = G.mode === 'left' ? 0 : G.mode === 'right' ? 1 : e.clientX < G.w / 2 ? 0 : 1, b = G.bats[side];
      b.human = true; b.seen = Date.now(); b.y = e.clientY; }
    back.focus();
  }
  function stop() {
    if (!on) return; on = false; last = Date.now();
    cancelAnimationFrame(raf); removeEventListener('resize', S._resize); removeEventListener('keydown', S._key, true); removeEventListener('keyup', S._key, true);
    G.keys = {}; clearTimeout(modesT); modesBox = null; if (el) el.remove(); el = null;
  }
})();
