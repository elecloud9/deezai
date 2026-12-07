/* Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE. */
// Toolbar badge: number of findings that need a look (checked every minute).
const BASE = 'http://127.0.0.1:8765';
chrome.alarms.create('poll', {periodInMinutes: 1});
async function poll() {
  try {
    const {key} = await chrome.storage.local.get('key');
    const kh = key ? {'X-Key': key} : {};
    const {token} = await (await fetch(BASE + '/api/token', {headers: kh, credentials: 'include'})).json();
    const s = await (await fetch(BASE + '/api/state', {headers: Object.assign({'X-AIW-Token': token}, kh), credentials: 'include'})).json();
    const n = s.counts['Needs a look'];
    const unsafe = (s.holding || []).some(h => h.status !== 'released');
    chrome.action.setBadgeText({text: unsafe ? '!' : n ? String(n) : ''});
    chrome.action.setBadgeBackgroundColor({color: unsafe || n ? '#B3261E' : '#16606B'});
    chrome.action.setTitle({title: unsafe ? 'DeezAI: unsafe AI in the holding area' : `DeezAI: ${n} need a look`});
  } catch (e) {
    chrome.action.setBadgeText({text: ''});
    chrome.action.setTitle({title: 'DeezAI is not running'});
  }
}
chrome.alarms.onAlarm.addListener(poll);
chrome.runtime.onStartup.addListener(poll);
chrome.runtime.onInstalled.addListener(poll);
