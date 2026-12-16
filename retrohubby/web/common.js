// Shared by the host screen and the phone page: texts, DOM helpers, a reconnecting socket.
'use strict';
const RH = (() => {
  let texts = {en: {}, pl: {}}, lang = 'en';

  async function loadTexts() {
    texts = await (await fetch('i18n.json', {cache: 'no-store'})).json();
  }
  function setLang(value) {
    if (value && texts[value]) lang = value;
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-t]').forEach(el => { el.textContent = t(el.dataset.t); });
  }
  function t(key, vars) {
    let s = (texts[lang] && texts[lang][key]) || texts.en[key] || key;
    if (vars) for (const k in vars) s = s.split('{' + k + '}').join(vars[k]);
    return s;
  }
  function num(v, digits) {
    const s = Number(v).toFixed(digits || 0);
    return lang === 'pl' ? s.replace('.', ',') : s;
  }

  // h('div.cls', {attr}, children...) builds elements without innerHTML.
  function h(tag, attrs, ...kids) {
    const [name, ...cls] = tag.split('.');
    const el = document.createElement(name || 'div');
    if (cls.length) el.className = cls.join(' ');
    if (attrs) for (const k in attrs) {
      const v = attrs[k];
      if (v == null || v === false) continue;
      if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
      else if (k === 'style' && typeof v === 'object') for (const [name, value] of Object.entries(v)) {
        if (name.startsWith('--')) el.style.setProperty(name, value); else el.style[name] = value;
      }
      else if (k === 'text') el.textContent = v;
      else el.setAttribute(k, v === true ? '' : v);
    }
    for (const kid of kids.flat()) if (kid != null && kid !== false)
      el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
    return el;
  }
  const $ = sel => document.querySelector(sel);

  function avatar(player, data, size) {
    const el = h('div.avatar', {style: {'--c': player.color}});
    if (size) Object.assign(el.style, {width: size + 'px', height: size + 'px', fontSize: size * .42 + 'px'});
    if (data) el.style.backgroundImage = 'url("' + data + '")';
    else el.textContent = (player.name || '?').slice(0, 1).toUpperCase();
    return el;
  }

  // WebSocket that reconnects with backoff and on returning to the tab.
  function socket(onOpen, onMessage, onState) {
    let ws = null, wait = 400, timer = null, stopped = false;
    function open() {
      clearTimeout(timer);
      if (stopped || (ws && ws.readyState <= 1)) return;
      ws = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws');
      ws.onopen = () => { wait = 400; onState(true); onOpen(); };
      ws.onmessage = e => { try { onMessage(JSON.parse(e.data)); } catch (err) { console.error(err); } };
      ws.onclose = () => {
        ws = null; onState(false);
        if (!stopped) { timer = setTimeout(open, wait); wait = Math.min(wait * 1.6, 3000); }
      };
    }
    document.addEventListener('visibilitychange', () => { if (!document.hidden) open(); });
    window.addEventListener('online', open);
    window.addEventListener('pageshow', open);
    open();
    return {
      send(msg) { if (ws && ws.readyState === 1) { ws.send(JSON.stringify(msg)); return true; } return false; },
      stop() { stopped = true; if (ws) ws.close(); },
      restart() { stopped = false; open(); },
    };
  }

  // Text in the interface language from an {en, pl} pair (game content).
  function pick(pair) { return pair ? (pair[lang] || pair.en || '') : ''; }

  // Each web/games/<id>.js registers {host: {...}, phone: {...}} here.
  const games = {};

  return {loadTexts, setLang, t, num, h, $, avatar, socket, pick, games, get lang() { return lang; }};
})();
