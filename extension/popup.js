/* Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE. */
const BASE = 'http://127.0.0.1:8765';
const $ = id => document.getElementById(id);
const say = t => { $('msg').textContent = t; };
let key = '', token = '';
const hdr = () => Object.assign({'Content-Type': 'application/json', 'X-AIW-Token': token}, key ? {'X-Key': key} : {});
async function getToken() { token = (await (await fetch(BASE + '/api/token', {headers: key ? {'X-Key': key} : {}, credentials: 'include'})).json()).token; }
chrome.storage.local.get('key').then(v => { key = v.key || ''; return getToken(); }).then(load, load);
const post = (p, b) => fetch(BASE + p, {method: 'POST', headers: hdr(), body: JSON.stringify(b || {}), credentials: 'include'}).then(r => r.json());
let state = null;
async function load() {
  try {
    state = await (await fetch(BASE + '/api/state', {headers: hdr(), credentials: 'include'})).json();
  } catch (e) {
    $('verdict').textContent = 'DeezAI is not running. Start it with:  python deezai.py --ui';
    document.querySelectorAll('.grid button').forEach(b => { b.disabled = true; }); return;
  }
  const look = state.verdict === 'HAVE A LOOK';
  $('verdict').className = 'verdict' + (look ? ' look' : '');
  $('verdict').textContent = (look ? 'Have a look: ' : 'Nothing unusual. ') + state.reason;
  $('c1').textContent = state.counts['Needs a look']; $('c2').textContent = state.counts['Worth knowing']; $('c3').textContent = state.counts['For info'];
  $('notice').textContent = 'Agent notice: ' + (state.notice ? 'on' : 'off');
  $('when').textContent = state.checked ? state.checked.slice(11, 16) : '';
}
$('spot').onclick = async () => { $('spot').disabled = true; say('Checking…'); try { say((await post('/api/spot')).summary); } finally { $('spot').disabled = false; load(); } };
$('holdall').onclick = async () => { const r = await post('/api/hold-all'); say(`Held back ${r.count} agent(s). You'll be alerted when any wakes.`); load(); };
$('notice').onclick = async () => { await post('/api/notice', {on: !(state && state.notice)}); load(); };
const open = p => chrome.tabs.create({url: BASE + p + (p.startsWith('/api/') ? '?t=' + encodeURIComponent(token) + (key ? '&k=' + encodeURIComponent(key) : '') : (key ? '?k=' + encodeURIComponent(key) : ''))});
$('sheet').onclick = () => open('/api/report.xlsx');
$('data').onclick = () => open('/api/data.zip');
$('dash').onclick = () => open('/');
$('sec').onclick = () => open('/security');
