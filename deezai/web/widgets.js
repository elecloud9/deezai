// Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
/* The AI dial and the news web on every page except the dashboard (which has its own).

   A faded DeezAI logo sits on the right edge, just above the helper, in the colour of the lab you are in. Press it and the same
   two floating widgets as on the dashboard appear: the rotary dial of AI on this device and the Reading list news web. They
   behave exactly as there: drag them anywhere, shrink them to their small icons, press an icon to open it again. They keep their
   place and size in the same browser settings as the dashboard's (aiw-dial, aiw-dial-min, aiw-web, aiw-web-min), so a widget
   you move on one page is in the same place on the next. They are on one page at a time: press the logo and they come to this
   page; press it again to hide them. Go to another page and they stay behind until you press that page's logo.

   The dial and web code below is copied from dashboard.html (look for "Rotary dial" and "News web" there), with these changes:
   the logo is the served icon, the dial pop-up has no "Ask the helper" (the helper lives on the dashboard), and the widgets are
   mounted on first use. widgets.css is made from the dashboard's rules for #dial and #nweb, all scoped to body.dz-wid. */
(function () {
  const PAGE = location.pathname, Q = new URLSearchParams(location.search), K = Q.get('k');
  if (window.DZWid || !window.DZ || ['/', '/signin', '/share', '/read', '/mini'].includes(PAGE) || Q.get('win') || Q.get('only')) return;
  window.DZWid = true;
  const SIDE_COLOURS = {dash: ['#F2C27A', -146], sec: ['#FF6B76', 164], hw: ['#2BB55A', -51], idx: ['#9FB0FF', 40], other: ['#3FB4C2', 0]};   // ring colour, hue turn of the teal logo
  const H = Object.assign({'Content-Type': 'application/json', 'X-AIW-Token': '__AIW_TOKEN__'}, K ? {'X-Key': K} : {});
  try { const st = sessionStorage.getItem('deezai-sec'); if (st) H['X-Sec'] = st; } catch (e) {}
  const $ = id => document.getElementById(id);
  const post = (u, b) => fetch(u, {method: 'POST', headers: H, body: JSON.stringify(b || {})}).then(r => r.json());
  let mounted = false, timer = 0, loadState = () => {};

  function mount(wrap) {
    wrap.insertAdjacentHTML('beforeend', `<div id="dial" aria-label="AI on this device"><div class="dhead"><button class="dgrip" id="dialGrip" aria-label="AI on this device dial. Drag it, or use the arrow keys to move it. Home puts it back."><svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path d="M6 1v10M1 6h10"/></svg>AI on this device</button><button class="dmin" id="dialMin" aria-label="Shrink the dial" aria-expanded="true" title="Shrink to the DeezAI logo">−</button></div><div class="face2" id="dialFace"><div class="rotor" id="dialRotor"></div><div class="hub2"><img id="dialOrb" alt=""><b id="dialN"></b></div><span class="stop" aria-hidden="true"></span><svg class="dlegend" viewBox="-30 -30 332 332" aria-hidden="true" focusable="false"><path id="dialArc" d="M-12.5 156.9 A150 150 0 0 0 284.5 156.9" fill="none"/><text><textPath href="#dialArc" startOffset="50%" text-anchor="middle"><tspan class="k" fill="#3FB4C2">●</tspan> Active <tspan class="k" fill="#8F94E0">●</tspan> Sleeping <tspan class="k" fill="#6FA8D6">●</tspan> Stasis <tspan class="k" fill="#9AA6A5">●</tspan> Installed <tspan class="k" fill="#8FB4FF">◌</tspan> Cloud</textPath></text></svg></div><button class="dmini" id="dialMini" type="button" aria-label="AI on this device, shrunk. Click or press Enter to open the dial; drag or use the arrow keys to move it." title="AI on this device · click to open the dial, drag to move"><img id="dialMiniOrb" alt=""><span class="cnt" id="dialMiniN" aria-hidden="true"></span><span class="plus" aria-hidden="true">+</span></button></div>
<div id="nweb" class="min" aria-label="Reading list news web"><div class="whead"><button class="wgrip" id="webGrip" aria-label="Reading list web. Drag it, or use the arrow keys to move it. Home puts it back.">Reading list</button><button class="wmin" id="webMin" aria-label="Shrink the reading list web" aria-expanded="false" title="Shrink">−</button></div><svg class="wface" id="webFace" viewBox="0 0 256 256" role="group" aria-label="Reading list: one spoke per slat, unread items as dew drops"></svg><button class="wmini" id="webMini" type="button" aria-label="Reading list web, shrunk. Click or press Enter to open it; drag or use the arrow keys to move it." title="Reading list · click to open, drag to move"><svg id="webMiniSvg" viewBox="0 0 64 64" aria-hidden="true"></svg><span class="cnt" id="webMiniN" aria-hidden="true"></span><span class="plus" aria-hidden="true">+</span></button></div>
<div class="dockpop" id="dockpop" role="dialog" aria-label="Agent details" hidden></div>`);
  function el(tag, attrs, ...kids) {               // builds DOM safely: all text via textContent
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) { if (k === 'class') e.className = v; else if (k === 'style') e.style.cssText = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v); }
    for (const c of kids) if (c != null) e.append(c instanceof Node ? c : document.createTextNode(String(c)));
    return e;
  }
    const choose = (name, choice) => post('/api/choice', {name, choice}).then(() => loadState());
  const STATE_STYLE = {active: ['#16606B', '#E4F0F1', 'Active now'], sleeping: ['#4A4F8C', '#ECEDF7', 'Sleeping'], stasis: ['#2C6E9E', '#E3EEF6', 'In stasis'], installed: ['#9AA6A5', '#F4F6F6', 'Installed, not running']};
  let lastState = null, dockHidden = false;
  function initials(n) { const w = n.replace(/\(.*?\)/g, '').trim().split(/\s+/); return (w.length > 1 ? w[0][0] + w[1][0] : w[0].slice(0, 2)).replace(/^./, c => c.toUpperCase()); }
  const DIAL_RING = {active: '#3FB4C2', sleeping: '#8F94E0', stasis: '#6FA8D6', installed: '#9AA6A5'};
  const ORDER = {active: 0, sleeping: 1, stasis: 2, installed: 3};
  function dialName(n) { return n.split(' (')[0].replace(/\s+(local LLM|local AI.*|AI editor|editor|browser automation|automation|workflow automation|workflow builder|personal AI agent|AI agent|agent manager|coding agent|agent|image AI|desktop|server|web UI|AI app platform)$/i, ''); }
  function renderDock(s) {
    lastState = s;
    const byName = {};
    for (const a of s.installed) byName[a.name] = {name: a.name, kind: a.kind, state: a.serving ? 'sleeping' : 'installed', where: a.where, serving: a.serving};
    for (const a of s.agents) byName[a.name] = Object.assign(byName[a.name] || {}, a);
    for (const a of (s.connected || [])) byName[a.name] = Object.assign(byName[a.name] || {}, a);
    const list = Object.values(byName).sort((x, y) => (ORDER[x.state] ?? 9) - (ORDER[y.state] ?? 9) || x.name.localeCompare(y.name));
    const sig = JSON.stringify(list.map(a => [a.name, a.state, a.choice, (a.serving || []).length]));
    if (sig === renderDock.sig) return; renderDock.sig = sig;
    // one ring for up to 10; past that an outer ring of 10 and an inner ring of 8 smaller holes; the rest open from the centre
    const C = 136, n = list.length, two = n > 10;
    const rings = two ? [{R: 104, size: 56, max: 10, font: 9.2}, {R: 57, size: 38, max: 8, font: 7.4}] : [{R: 90, size: 58, max: 10, font: 9.5}];
    const scale = ($('dialFace').offsetWidth || 272) / 272;
    let k = 0; const holes = [];
    for (const ring of rings) {
      const part = list.slice(k, k + ring.max); k += part.length;
      const step = part.length > 1 ? Math.min(two ? 300 / (ring.max - 1) : 40, 300 / (part.length - 1)) : 0;
      part.forEach((a, i) => {
        const t = (95 - i * step) * Math.PI / 180, ring2 = DIAL_RING[a.state] || DIAL_RING.installed, word = (STATE_STYLE[a.state] || STATE_STYLE.installed)[2];
        const nm = dialName(a.name), lw = Math.max(...nm.split(/\s+/).map(w => w.length));
        const fs = Math.max(ring.size < 50 ? 5.4 : 6.6, Math.min(ring.font, (ring.size * 0.84) / (lw * 0.6)));
        holes.push(el('button', {class: 'hole' + (a.state === 'active' ? ' active' : '') + (a.kind === 'cloud-helper' ? ' cloud' : ''), 'aria-label': `${a.name}: ${word}`, title: `${a.name}: ${word}`,
          style: `left:${(C + ring.R * Math.sin(t)) * scale}px;top:${(C - ring.R * Math.cos(t)) * scale}px;border-color:${ring2};width:${ring.size * scale}px;height:${ring.size * scale}px;margin:${-ring.size * scale / 2}px 0 0 ${-ring.size * scale / 2}px`,
          onclick: e => { e.stopPropagation(); openPop(a); }}, el('span', {style: `font-size:${fs.toFixed(1)}px`}, nm)));
      });
    }
    const rest = list.slice(k);
    $('dialN').textContent = n ? (rest.length ? `+${rest.length} more` : `${n} AI`) : '';
    $('dialMiniN').textContent = n ? String(n) : '';
    $('dialN').parentNode.classList.toggle('more', rest.length > 0);
    $('dialN').parentNode.onclick = rest.length ? e => { e.stopPropagation(); openMore(list); } : null;
    $('dialN').parentNode.title = rest.length ? `${n} AI in all. Show the full list.` : '';
    $('dialRotor').replaceChildren(...(n ? holes : [el('div', {class: 'none'}, 'No AI programs or AI in use yet')]));
  }
  function openMore(list) {
    const p = $('dockpop');
    p.replaceChildren(el('b', {style: 'font-size:16px'}, `All AI (${list.length})`),
      el('div', {style: 'display:grid;gap:4px;margin-top:8px;max-height:50vh;overflow:auto'}, ...list.map(a => {
        const [ring, , word] = STATE_STYLE[a.state] || STATE_STYLE.installed;
        return el('button', {class: 'btn s', style: 'justify-content:flex-start;text-align:left;gap:8px', onclick: () => openPop(a)},
          el('i', {style: `flex:none;width:10px;height:10px;border-radius:50%;background:${DIAL_RING[a.state] || DIAL_RING.installed};${a.kind === 'cloud-helper' ? 'outline:1.5px dashed #8FB4FF;outline-offset:1px' : ''}`}),
          el('span', {}, a.name), el('span', {class: 'sub', style: 'margin-left:auto'}, word)); })),
      el('div', {class: 'row', style: 'margin-top:10px'}, el('button', {class: 'btn s', onclick: () => { p.hidden = true; }}, 'Close')));
    p.hidden = false;
    const r = $('dial').getBoundingClientRect(), W = innerWidth, H = innerHeight, pw = Math.min(340, W - 32);
    let x = r.left - pw - 12; if (x < 8) x = Math.min(W - pw - 8, r.right + 12);
    Object.assign(p.style, {left: x + 'px', top: Math.max(8, Math.min(H - p.offsetHeight - 8, r.top)) + 'px', bottom: 'auto', transform: 'none', width: pw + 'px'});
  }
  function openPop(a) {
    const p = $('dockpop'); const [ring, , word] = STATE_STYLE[a.state] || STATE_STYLE.installed;
    const acts = el('div', {class: 'row', style: 'gap:6px;margin-top:10px'});
    if (a.pids) {
      acts.append(el('button', {class: 'btn s', onclick: () => { choose(a.name, 'allow'); p.hidden = true; }}, 'Allow'),
        el('button', {class: 'btn s', onclick: () => { choose(a.name, 'hold'); p.hidden = true; }}, 'Hold back for now'));
    }
    acts.append(el('button', {class: 'btn s', onclick: () => { p.hidden = true; }}, 'Close'));   // (no 'Ask the helper' here: that is on the dashboard)
    p.replaceChildren(...[el('b', {style: 'font-size:16px'}, a.name),
      el('div', {style: `margin-top:4px;font-size:13px;font-weight:600;color:${ring}`}, word + (a.choice ? ` · ${a.choice === 'allow' ? 'Allowed' : 'Held back'}` : '')),
      a.code && a.code !== 'Unknown' ? el('div', {style: 'margin-top:6px;font-size:13px'}, el('b', {}, 'Code: '), a.code + (a.code_detail ? ` · ${a.code_detail}` : '')) : null,
      el('div', {class: 'sub', style: 'margin-top:6px;line-height:1.5'}, a.explain || 'An AI app installed on this device.'),
      a.serving ? el('div', {style: 'margin-top:6px;font-size:13px'}, el('b', {}, `Models it offers (${a.serving.length}): `), a.serving.length ? a.serving.join(', ') : 'none downloaded yet') : null,
      a.where ? el('div', {class: 'sub', style: 'margin-top:4px;word-break:break-all'}, a.where) : null,
      a.since ? el('div', {class: 'sub'}, `Running since ${a.since}`) : null, acts].filter(Boolean));
    p.hidden = false;
    const r = $('dial').getBoundingClientRect(), W = innerWidth, H = innerHeight, pw = Math.min(340, W - 32);
    let x = r.left - pw - 12; if (x < 8) x = Math.min(W - pw - 8, r.right + 12);
    const y = Math.max(8, Math.min(H - p.offsetHeight - 8, r.top));
    Object.assign(p.style, {left: x + 'px', top: y + 'px', bottom: 'auto', transform: 'none', width: pw + 'px'});
  }
    loadState = () => fetch('/api/state', {headers: H}).then(r => r.ok ? r.json() : null).then(s => { if (s && s.installed) renderDock(s); }).catch(() => {});
  // ---- Rotary dial: drag anywhere, remembered ----
  (function () {
    const d = $('dial'), orb = {src: '/apple-touch-icon.png'}; if (orb) { $('dialOrb').src = orb.src; $('dialMiniOrb').src = orb.src; }
    const stopA = 128 * Math.PI / 180, st = d.querySelector('.stop');
    const place = () => { const S = d.querySelector('.face2').offsetWidth || 272, c = S / 2, r = S / 2 - 8;
      Object.assign(st.style, {left: (c + r * Math.sin(stopA)) + 'px', top: (c - r * Math.cos(stopA) - 3) + 'px', transform: `rotate(${128 + 90}deg)`}); };
    let pos = null; try { pos = JSON.parse(localStorage.getItem('aiw-dial') || 'null'); } catch (e) {}
    // the open dial's legend runs about 26px outside the rim, so keep that much room at the sides and bottom
    const pad = () => d.classList.contains('min') ? 0 : 26;
    const home = () => ({x: Math.max(8, innerWidth - 272 - 130), y: Math.max(8, innerHeight - 290 - 26)});
    const clamp = p => ({x: Math.min(Math.max(pad(), p.x), Math.max(0, innerWidth - d.offsetWidth - pad())), y: Math.min(Math.max(0, p.y), Math.max(0, innerHeight - d.offsetHeight - pad()))});
    const apply = (save) => { pos = clamp(pos || home()); d.style.left = pos.x + 'px'; d.style.top = pos.y + 'px'; if (save) try { localStorage.setItem('aiw-dial', JSON.stringify(pos)); } catch (e) {} };
    // shrink first if it was shrunk: a saved spot is checked against the dial's size, and checking a shrunk dial's spot
    // against the open dial's size pushed it up and left towards the middle every time a page opened
    try { if (localStorage.getItem('aiw-dial-min') === '1') { d.classList.add('min'); $('dialMin').setAttribute('aria-expanded', 'false'); } } catch (e) {}
    apply(false); place(); addEventListener('resize', () => { apply(false); place(); renderDock.sig = null; if (lastState) renderDock(lastState); });
    d.addEventListener('pointerdown', e => {
      if (e.button || e.target.closest('.hole,.dmin')) return;
      const sx = e.clientX, sy = e.clientY, start = Object.assign({}, pos); let moved = false;
      const mv = ev => { const dx = ev.clientX - sx, dy = ev.clientY - sy; if (!moved && Math.abs(dx) + Math.abs(dy) < 4) return;
        moved = true; d.classList.add('drag'); $('dockpop').hidden = true; pos = {x: start.x + dx, y: start.y + dy}; apply(false); };
      const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); removeEventListener('pointercancel', up); d.classList.remove('drag'); if (moved) { apply(true); d.dataset.dragged = '1'; setTimeout(() => { delete d.dataset.dragged; }, 0); } };
      addEventListener('pointermove', mv); addEventListener('pointerup', up); addEventListener('pointercancel', up);
    });
    const keyMove = e => {
      if (e.key === 'Home') { e.preventDefault(); pos = home(); apply(true); return; }
      const k = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key]; if (!k) return;
      e.preventDefault(); const m = e.shiftKey ? 60 : 20; pos = {x: pos.x + k[0] * m, y: pos.y + k[1] * m}; apply(true); };
    $('dialGrip').addEventListener('keydown', keyMove); $('dialMini').addEventListener('keydown', keyMove);
    $('dialGrip').addEventListener('dblclick', () => { pos = home(); apply(true); });
    // shrinking keeps the spot under the top-right corner of the dial, so the spiral appears where the − was
    const setMin = (m, focus) => { const r = d.getBoundingClientRect(); d.classList.toggle('min', m); $('dialMin').setAttribute('aria-expanded', String(!m));
      if (focus) pos = {x: r.right - d.offsetWidth, y: r.top};
      try { localStorage.setItem('aiw-dial-min', m ? '1' : '0'); } catch (e) {} apply(focus); place();
      if (focus) (m ? $('dialMini') : $('dialMin')).focus(); };
    $('dialMin').onclick = () => setMin(true, true);
    $('dialMini').addEventListener('click', () => { if (!d.dataset.dragged) setMin(false, true); });
    try { if (localStorage.getItem('aiw-dial-min') === '1') setMin(true); } catch (e) {}
    // for the tidy button: shrink, place and read the dial from outside
    (window.DZW = window.DZW || {}).dial = {el: d, min: m => setMin(m, false), place: (x, y) => { pos = {x, y}; apply(true); },
      state: () => ({pos: Object.assign({}, pos), min: d.classList.contains('min')})};
  })();

  // ---- News web: the Reading list's door on the dashboard. Built like the dial: drag anywhere, shrink, remembered ----
  (function () {
    const w = $('nweb'), NS = 'http://www.w3.org/2000/svg';
    const sv = (p, t, a, txt) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (txt != null) e.textContent = txt; p.appendChild(e); return e; };
    const go = h => location.href = (K ? '/reading?k=' + encodeURIComponent(K) : '/reading') + (h || '');
    let data = {unread: 0, slats: []};
    function web(svg, c, R, rings, full) {
      svg.replaceChildren();
      sv(svg, 'circle', {cx: c, cy: c, r: R + (full ? 6 : 3), fill: '#0b2a30', stroke: '#3FB4C2', 'stroke-width': full ? 2 : 1.5});
      const g = sv(svg, 'g', {class: 'sw'}), n = Math.max(data.slats.length, 6);
      for (let r = 1; r <= rings; r++) {
        const rr = R * r / rings, pts = [];
        for (let i = 0; i < n; i++) { const a = (i * 360 / n - 90) * Math.PI / 180; pts.push((c + rr * Math.cos(a)).toFixed(1) + ',' + (c + rr * Math.sin(a)).toFixed(1)); }
        sv(g, 'polygon', {points: pts.join(' '), fill: 'none', stroke: '#9FD9E0', 'stroke-width': full ? 1 : .8, opacity: .7});
      }
      data.slats.forEach((s, i) => {
        const a = (i * 360 / n - 90) * Math.PI / 180, x2 = c + R * Math.cos(a), y2 = c + R * Math.sin(a);
        const holder = full ? sv(g, 'a', {href: '#', 'aria-label': `${s.name}: ${s.unread} unread. Open this slat`}) : g;
        if (full) holder.addEventListener('click', e => { e.preventDefault(); if (!w.dataset.dragged) go('#slat-' + s.id); });
        sv(holder, 'line', {x1: c, y1: c, x2, y2, stroke: '#DDEFF1', 'stroke-width': full ? 1.4 : .9});
        if (!full) return;
        sv(holder, 'line', {x1: c, y1: c, x2, y2, stroke: 'transparent', 'stroke-width': 16});       // a wider target to tap
        s.drops.forEach((d, j) => { const rr = R * (0.34 + j * 0.15);
          sv(holder, 'circle', {cx: c + rr * Math.cos(a), cy: c + rr * Math.sin(a), r: 5.5, fill: s.colour, stroke: '#fff', 'stroke-width': 1}).appendChild(document.createElementNS(NS, 'title')).textContent = d.title; });
        const la = a + 0.36, lx = c + (R - 24) * Math.cos(la), ly = c + (R - 24) * Math.sin(la);   // between spokes, inside the rim
        sv(holder, 'text', {x: lx, y: ly + 4, 'text-anchor': 'middle', fill: '#DDEFF1', 'font-size': 10.5, 'font-weight': 700, 'paint-order': 'stroke', stroke: '#041013', 'stroke-width': 3}, s.name.length > 9 ? s.name.slice(0, 8) + '…' : s.name);
      });
      if (full) {
        const hub = sv(svg, 'a', {href: '#', 'aria-label': `Open the reading list: ${data.unread} unread`});
        hub.addEventListener('click', e => { e.preventDefault(); if (!w.dataset.dragged) go(); });
        sv(hub, 'circle', {cx: c, cy: c, r: 24, fill: '#061418', stroke: '#3FB4C2', 'stroke-width': 2.5});
        sv(hub, 'text', {x: c, y: c + 5, 'text-anchor': 'middle', fill: '#fff', 'font-size': 15, 'font-weight': 800}, String(data.unread));
        if (data.sift) {                                     // a weekly sift is waiting: a small spider on the hub, nothing else
          const sp = sv(hub, 'g', {transform: `translate(${c + 15},${c - 17})`});
          sv(sp, 'title', {}, `${data.sift} headline(s) to sift this week`);
          for (const [x1, y1, x2, y2] of [[-3, -1, -8, -6], [-3, 0, -9, 0], [-3, 1, -8, 6], [-2, 2, -5, 8], [3, -1, 8, -6], [3, 0, 9, 0], [3, 1, 8, 6], [2, 2, 5, 8]])
            sv(sp, 'line', {x1, y1, x2, y2, stroke: '#FECC02', 'stroke-width': 1.4, 'stroke-linecap': 'round'});
          sv(sp, 'circle', {cx: 0, cy: 0, r: 3.6, fill: '#FECC02'}); sv(sp, 'circle', {cx: 0, cy: -4.5, r: 2.2, fill: '#FECC02'});
          hub.setAttribute('aria-label', `Open the reading list: ${data.unread} unread, ${data.sift} headlines to sift`);
        }
      }
    }
    function draw() { web($('webFace'), 128, 112, 5, true); web($('webMiniSvg'), 32, 27, 3, false); $('webMiniN').textContent = data.unread ? String(data.unread) : ''; }
    function refresh() { fetch('/api/reading/web', {headers: H}).then(r => r.ok ? r.json() : null).then(d => { if (d && d.slats) { data = d; draw(); } }).catch(() => {}); }
    draw(); refresh(); setInterval(refresh, 60000);
    // place, drag and shrink, the same way as the dial
    let pos = null; try { pos = JSON.parse(localStorage.getItem('aiw-web') || 'null'); } catch (e) {}
    const home = () => ({x: Math.max(8, innerWidth - 84), y: Math.max(8, innerHeight - 176 - (w.classList.contains('min') ? 64 : 300))});
    const clamp = p => ({x: Math.min(Math.max(0, p.x), Math.max(0, innerWidth - w.offsetWidth)), y: Math.min(Math.max(0, p.y), Math.max(0, innerHeight - w.offsetHeight))});
    const apply = save => { pos = clamp(pos || home()); w.style.left = pos.x + 'px'; w.style.top = pos.y + 'px'; if (save) try { localStorage.setItem('aiw-web', JSON.stringify(pos)); } catch (e) {} };
    w.addEventListener('pointerdown', e => {
      if (e.button || e.target.closest('.wmin')) return;
      const sx = e.clientX, sy = e.clientY, start = Object.assign({}, pos); let moved = false;
      const mv = ev => { const dx = ev.clientX - sx, dy = ev.clientY - sy; if (!moved && Math.abs(dx) + Math.abs(dy) < 4) return; moved = true; w.classList.add('drag'); pos = {x: start.x + dx, y: start.y + dy}; apply(false); };
      const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); removeEventListener('pointercancel', up); w.classList.remove('drag');
        if (moved) { apply(true); w.dataset.dragged = '1'; setTimeout(() => { delete w.dataset.dragged; }, 0); } };
      addEventListener('pointermove', mv); addEventListener('pointerup', up); addEventListener('pointercancel', up);
    });
    const keyMove = e => {
      if (e.key === 'Home') { e.preventDefault(); pos = home(); apply(true); return; }
      const k = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key]; if (!k) return;
      e.preventDefault(); const m = e.shiftKey ? 60 : 20; pos = {x: pos.x + k[0] * m, y: pos.y + k[1] * m}; apply(true); };
    $('webGrip').addEventListener('keydown', keyMove); $('webMini').addEventListener('keydown', keyMove);
    const setMin = (m, focus) => { const r = w.getBoundingClientRect(); w.classList.toggle('min', m); $('webMin').setAttribute('aria-expanded', String(!m));
      if (focus) pos = {x: r.left, y: m ? r.top : Math.max(0, r.bottom - 300)};
      try { localStorage.setItem('aiw-web-min', m ? '1' : '0'); } catch (e) {} apply(focus); if (focus) (m ? $('webMini') : $('webMin')).focus(); };
    $('webMin').onclick = () => setMin(true, true);
    $('webMini').addEventListener('click', () => { if (!w.dataset.dragged) setMin(false, true); });
    let startMin = true; try { startMin = localStorage.getItem('aiw-web-min') !== '0'; } catch (e) {}
    setMin(startMin); apply(false); addEventListener('resize', () => apply(false));
    (window.DZW = window.DZW || {}).web = {el: w, min: m => setMin(m, false), place: (x, y) => { pos = {x, y}; apply(true); },
      state: () => ({pos: Object.assign({}, pos), min: w.classList.contains('min')})};
  })();
    mounted = true;
  }

  function start() {
    const lab = DZ.labOf ? DZ.labOf(PAGE) : 'other', [ring, hue] = SIDE_COLOURS[lab] || SIDE_COLOURS.other;
    document.body.classList.add('dz-wid');
    const wrap = DZ.mk('div', {id: 'dzWidgets', hidden: ''});
    const btn = DZ.mk('button', {type: 'button', id: 'dzDialBtn', 'aria-pressed': 'false'}, DZ.mk('img', {src: '/apple-touch-icon.png', alt: '', 'aria-hidden': 'true'}));
    btn.style.setProperty('--sc', ring); btn.style.setProperty('--sh', hue + 'deg');
    const show = on => {
      wrap.hidden = !on;                                           // shown first, so the widgets can measure themselves when they are made
      if (on && !mounted) mount(wrap);
      btn.setAttribute('aria-pressed', String(on));
      btn.setAttribute('aria-label', on ? 'Hide the AI dial and the news web' : 'Show the AI dial and the news web on this page');
      btn.title = on ? 'Hide the AI dial and news web' : 'Show the AI dial and news web';
      clearInterval(timer); if (on) { loadState(); timer = setInterval(loadState, 5000); }
    };
    btn.onclick = () => show(wrap.hidden);
    document.body.append(wrap, btn);
    show(false);
  }
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', start) : start();
})();
