// Host screen: lobby with QR, the game on the big screen, results.
'use strict';
(() => {
  const {t, h, $} = RH;
  const params = new URLSearchParams(location.hash.slice(1));
  const token = params.get('token') || '';
  let S = null, avatars = {}, sock = null, lastQR = '', qrCanvas = null;
  let deadline = 0, lastStep = '', audio = null, quitting = false;
  let selected = localStorage.getItem('rh:game') || 'reflex';
  let marathon = localStorage.getItem('rh:marathon') === '1';
  let mgames = null;   // games chosen for a marathon, in playing order
  try { mgames = JSON.parse(localStorage.getItem('rh:mgames')); } catch (e) { /* first run */ }
  const saveMarathon = () => localStorage.setItem('rh:mgames', JSON.stringify(mgames));

  // --- sound ----------------------------------------------------------------
  function beep(freq, dur, type, delay) {
    const volume = S ? S.settings.volume / 100 : 0;
    if (!volume) return;
    try {
      audio = audio || new (window.AudioContext || window.webkitAudioContext)();
      const o = audio.createOscillator(), g = audio.createGain(), at = audio.currentTime + (delay || 0);
      o.type = type || 'square'; o.frequency.value = freq;
      g.gain.setValueAtTime(.11 * volume, at); g.gain.exponentialRampToValueAtTime(.0001, at + dur);
      o.connect(g).connect(audio.destination); o.start(at); o.stop(at + dur);
    } catch (e) { /* no audio device */ }
  }
  document.addEventListener('pointerdown', () => { if (audio && audio.state === 'suspended') audio.resume(); });

  // --- helpers --------------------------------------------------------------
  const player = id => (S.players.find(p => p.id === id) || {id, name: '?', color: '#63636c'});
  const av = (p, size) => RH.avatar(p, avatars[p.id], size);
  const fanfare = () => { beep(523, .1); beep(784, .16, 'square', .1); };
  function countdown(cls) { return h('span.mono' + (cls ? '.' + cls : ''), {'data-count': '1'}); }
  // A text with a live countdown in place of {s}.
  function withCount(key) {
    const [before, after] = t(key).split('{s}');
    return [before, countdown(), after || ''];
  }

  function drawQR(url) {
    if (url === lastQR && qrCanvas) return qrCanvas;
    const q = new QRCode(-1, 1); q.addData(url); q.make();
    const n = q.getModuleCount(), cell = 8, pad = 3, c = document.createElement('canvas');
    c.width = c.height = (n + pad * 2) * cell;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#f5f5f6'; ctx.fillRect(0, 0, c.width, c.height);
    ctx.fillStyle = '#070708';
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++)
      if (q.isDark(y, x)) ctx.fillRect((x + pad) * cell, (y + pad) * cell, cell, cell);
    c.className = 'qr';
    lastQR = url; qrCanvas = c;
    return c;
  }

  // --- views ----------------------------------------------------------------
  function lobby() {
    const joinUrl = S.url ? S.url + '?room=' + S.room : '';
    const ready = S.players.filter(p => p.ready && p.connected).length;
    if (!S.games.some(g => g.id === selected)) selected = S.games[0].id;
    if (!Array.isArray(mgames)) mgames = S.games.map(g => g.id);
    mgames = mgames.filter(id => S.games.some(g => g.id === id));
    const playable = id => ready >= S.games.find(g => g.id === id).min;
    const queue = mgames.filter(playable);
    const chosen = marathon ? {min: S.min} : S.games.find(g => g.id === selected);
    const canStart = ready >= chosen.min && (!marathon || queue.length > 0);
    const many = S.max > 8, slots = [];
    for (let i = 0; i < S.max; i++) {
      const p = S.players[i];
      if (!p) { slots.push(h('div.slot.empty', null, h('div.avatar'), h('span.dim', null, '—'))); continue; }
      slots.push(h('div.slot' + (p.ready ? '.ready' : '') + (p.connected ? '' : '.off'), null,
        av(p, many ? 36 : 52),
        h('div.who', null, h('b', null, p.name),
          h('span.state', null, p.connected ? t(p.ready ? 'ready' : 'not_ready') : t('offline'))),
        h('button.kick', {title: t('kick'), 'aria-label': t('kick'), onclick: () => sock.send({t: 'kick', id: p.id})}, '×')));
    }
    const help = h('details.help', null, h('summary', null, t('help')),
      h('ol', null, ['help_1', 'help_2', 'help_3', 'help_4'].map(k => h('li', null, t(k)))),
      S.addresses.length > 1 ? h('p.dim', null, t('other_addresses') + ' ',
        h('span.mono', null, S.addresses.slice(1).join(' · '))) : null);
    return h('section.lobby', null,
      h('div.panel.join', null,
        h('h1', null, t('join_title')),
        S.url ? drawQR(joinUrl) : h('div.qr.none', null, t('no_network')),
        h('p.muted', null, t('join_scan')),
        S.url ? h('p.url', null, h('span.dim', null, t('join_or') + ' '), h('span.mono', null, S.url.replace(/^http:\/\//, '').replace(/\/$/, ''))) : null,
        h('div.code', null, h('span.muted', null, t('room_code')), h('b.pixel', null, S.room)),
        h('p.dim.small', null, t('same_wifi')),
        help),
      h('div.side', null,
        h('div.panel.players', null,
          h('div.head', null, h('h2', null, t('players')), h('span.mono.muted', null, t('players_count', {n: S.players.length, max: S.max}))),
          S.players.length ? null : h('p.muted.pulse.waiting', null, t('waiting_players')),
          h('div.slots' + (many ? '.many' : ''), {style: {'--cols': String(many ? S.max / 2 : 4)}}, slots)),
        h('div.panel.pick', null,
          h('span.muted', null, t('choose_game')),
          // One game, or in a marathon: tap cards to add or remove them; the badge is the playing order.
          h('div.cards' + (marathon ? '.picking' : ''), null, S.games.map(g => {
            const order = mgames.indexOf(g.id), on = marathon ? order >= 0 : g.id === selected;
            return h('button.gamecard' + (on ? '.on' : '') + (marathon && on && !playable(g.id) ? '.skip' : ''), {
              'aria-pressed': String(on),
              onclick: () => {
                if (marathon) { if (order >= 0) mgames.splice(order, 1); else mgames.push(g.id); saveMarathon(); }
                else { selected = g.id; localStorage.setItem('rh:game', g.id); }
                render();
              }},
            marathon && on ? h('i.order.mono', null, String(order + 1)) : null,
            h('b.pixel', null, g.title), h('span.dim.small.mono', {title: t('players_min', {n: g.min})}, g.min + '+'));
          })),
          h('div.mrow', null,
            h('button.marathon' + (marathon ? '.on' : ''), {'aria-pressed': String(marathon), onclick: () => {
              marathon = !marathon; localStorage.setItem('rh:marathon', marathon ? '1' : '0'); render(); }},
            h('i.box', null, marathon ? '✓' : ''), h('b', null, t('marathon')),
            h('span.dim.small', null, t('marathon_count', {n: queue.length}))),
            marathon ? h('button.btn.ghost.small.mall', {onclick: () => { mgames = S.games.map(g => g.id); saveMarathon(); render(); }}, t('marathon_all')) : null,
            marathon ? h('button.btn.ghost.small.mrandom', {onclick: () => {
              const pool = S.games.map(g => g.id).filter(playable);
              const from = pool.length >= 3 ? pool : S.games.map(g => g.id);
              for (let i = from.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [from[i], from[j]] = [from[j], from[i]]; }
              mgames = from.slice(0, 3); saveMarathon(); render();
            }}, t('marathon_random')) : null),
          h('p.desc', null, marathon ? t('desc_marathon') : t('desc_' + selected)),
          h('button.btn.primary.start', {disabled: !canStart, onclick: () => {
            beep(660, .12);
            sock.send(marathon ? {t: 'start', game: 'marathon', games: queue} : {t: 'start', game: selected});
          }}, t('start')),
          ready < chosen.min ? h('p.dim.small.center', null, t('need_players', {n: chosen.min}))
            : !canStart ? h('p.dim.small.center', null, t('marathon_none')) : null)));
  }

  // Players of this game with their running score; a tick once they have answered.
  function strip(g) {
    const many = g.players.length > 8;
    return h('div.strip' + (many ? '.many' : ''), null, g.players.map(id => {
      const p = player(id), done = g.answered.includes(id);
      return h('div.chip' + (done ? '.done' : '') + (p.connected ? '' : '.off'), null, av(p, many ? 30 : 44),
        h('div', null, h('b', null, p.name), h('span.pixel.score', null, String(g.scores[id] || 0))));
    }));
  }
  const inGame = g => g.players.filter(id => player(id).connected).length;

  // What a game module may use to draw the big screen.
  const ctx = {
    player: id => player(id), av: (p, size) => av(p, size), countdown, withCount, beep, fanfare,
    answered: g => h('p.dim', null, t('answered', {n: g.answered.length, m: inGame(g)})),
    // Round results: place, avatar, name, the game's value, points (+ bonus) and total.
    // More than 8 rows go into two narrower columns so 16 players fit on one screen.
    rankTable(title, rows, value, extra) {
      const many = rows.length > 8;
      const table = part => h('table.rank' + (many ? '.many' : ''), null, part.map(r => {
        const p = player(r.id), pts = (r.points || 0) + (r.bonus || 0);
        return h('tr' + (r.place === 1 ? '.first' : ''), null,
          h('td.pixel.place', null, r.place ? '#' + r.place : '–'),
          h('td', null, av(p, many ? 30 : 52)),
          h('td.name', null, p.name),
          h('td.mono.value', null, value(r)),
          h('td.pixel.pts', null, pts ? '+' + pts : ''),
          h('td.pixel.total', null, String(r.total)));
      }));
      const half = Math.ceil(rows.length / 2);
      return h('div.reveal', null,
        h('h2.pixel', null, title),
        extra || null,
        many ? h('div.rank2', null, table(rows.slice(0, half)), table(rows.slice(half))) : table(rows),
        h('p.dim', null, withCount('next_in')));
    },
  };
  const module = () => RH.games[S.game_id];
  const titleOf = id => (S.games.find(g => g.id === id) || {title: ''}).title;

  function game() {
    const g = S.game, m = module();
    const center = m ? m.host.view(g, ctx) : h('div');
    return h('section.game', null, center, strip(g));
  }

  // Marathon: the screen between two games. No scores here; they come after the last game.
  function between() {
    const m = S.marathon;
    return h('section.between', null,
      h('span.muted.pixel.small', null, t('marathon_game', {n: m.index, m: m.count})),
      h('h1.pixel.huge.pop', null, m.title),
      h('p.rule', null, t('desc_' + m.next)),
      h('ol.queue', null, m.queue.map((id, i) => h('li' + (i + 1 < m.index ? '.done' : i + 1 === m.index ? '.now' : ''), null,
        h('span.pixel', null, titleOf(id))))),
      h('p.dim', null, withCount('starts_in')));
  }

  // Titles from the games: who was fastest, closest, sneakiest… (ties share one).
  // A game's one or two titles fit under the podium; a marathon's (one per game) get their own column.
  function awards(column) {
    if (!S.awards || !S.awards.length) return null;
    return h(column ? 'div.panel.awards.column' + (S.awards.length > 9 ? '.dense' : '') : 'div.awards', null,
      h('h2', null, t('awards')),
      h('div.awardgrid', null, S.awards.map(a => h('div.award', null,
        h('div.faces', null, a.ids.slice(0, 3).map(id => av(player(id), 30))),
        h('div', null,
          h('b.pixel', null, t('aw_' + a.key)),
          h('span', null, h('span', null, a.ids.map(id => player(id).name).join(', ')),
            h('span.dim.mono', null, '  ' + t('aw_' + a.key + '_v', {v: RH.num(a.value)}))))))));
  }

  function results() {
    const rows = S.final.map(r => ({...r, p: player(r.id)}));
    const many = S.players.length > 8, column = (S.awards || []).length > 2;
    const podium = [rows[1], rows[0], rows[2]].filter(Boolean);
    const again = S.players.filter(p => p.ready && p.connected).length;
    const evening = [...S.players].sort((a, b) => b.evening - a.evening);
    return h('section.results' + (many ? '.many' : '') + (column ? '.awarded' : ''), null,
      h('div.panel.final', null,
        h('h1.pixel', null, S.marathon ? t('marathon_final') : t('final')),
        h('div.podium', null, podium.map(r => h('div.step.p' + r.place, null,
          av(r.p, many ? (r.place === 1 ? 72 : 56) : r.place === 1 ? 120 : 88), h('b', null, r.p.name), h('span.pixel.score', null, String(r.score)),
          h('div.block.pixel', null, '#' + r.place)))),
        rows.length > 3 ? h('ol.rest', {start: 4}, rows.slice(3).map(r => h('li', null, h('span', null, r.p.name), h('b.pixel', null, String(r.score))))) : null,
        column ? null : awards(false)),
      column ? awards(true) : null,
      h('div.panel.tonight', null,
        h('h2', null, t('tonight')),
        h('ol', null, evening.map(p => h('li', null, av(p, many ? 26 : 36), h('span', null, p.name), h('b.pixel', null, String(p.evening))))),
        h('p.muted', null, t('want_again', {n: again, m: S.players.filter(p => p.connected).length})),
        h('button.btn.primary', {onclick: () => sock.send({t: 'lobby'})}, t('back_lobby'))));
  }

  // --- render loop ----------------------------------------------------------
  function render() {
    RH.setLang(S.lang);
    const g = S.game;
    const m = S.marathon, prefix = m ? t('marathon_short') + ' ' + m.index + '/' + m.count + '  ·  ' : '';
    $('#topMid').replaceChildren(...(S.phase === 'game' && g
      ? [h('span.pixel', null, prefix + titleOf(S.game_id) + '  ·  ' + t('round', {n: g.round, m: g.rounds}))]
      : S.phase === 'between' && m ? [h('span.pixel', null, t('marathon_short') + '  ·  ' + t('marathon_game', {n: m.index, m: m.count}))]
      : S.phase === 'results' ? [h('span.pixel', null, m ? t('marathon_short') : titleOf(S.game_id))] : []));
    const view = S.phase === 'game' && g ? game() : S.phase === 'between' && m ? between()
      : S.phase === 'results' ? results() : lobby();
    $('#stage').replaceChildren(view);
    fitScale();
    // Again once fonts and pop-in animations have settled.
    fitTimers.forEach(clearTimeout);
    fitTimers = [450, 2600].map(ms => setTimeout(fitScale, ms));
    $('#endBtn').hidden = !(S.phase === 'game' || S.phase === 'between');
    tick();
  }

  // Bigger text for a TV across the room on game, between and result screens, but only when the
  // screen still fits; the lobby keeps its layout (its QR code and room code are big already).
  function spills() {
    const stage = $('#stage'), box = stage.getBoundingClientRect();
    return [...stage.querySelectorAll('*')].some(el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && (r.top < box.top - 2 || r.bottom > box.bottom + 2);
    });
  }
  let fitTimers = [];
  if (document.fonts) document.fonts.ready.then(() => { if (S) fitScale(); });
  window.addEventListener('resize', () => { if (S) fitScale(); });
  function fitScale() {
    const want = S.phase === 'lobby' ? 1 : S.settings.scale / 100;
    document.body.style.setProperty('--scale', String(want));
    if (want > 1 && spills()) document.body.style.setProperty('--scale', '1');
  }

  function onState(st) {
    const g = st.game;
    S = st;
    if (st.phase === 'between' && st.marathon) {
      deadline = performance.now() + st.marathon.ends_in * 1000;
      if (lastStep !== 'between') { beep(392, .12); beep(523, .12, 'square', .12); beep(659, .2, 'square', .24); }
      lastStep = 'between';
    } else if (g) {
      deadline = performance.now() + g.ends_in * 1000;
      const m = module();
      if (m && m.host.onState) m.host.onState(g, ctx);
      lastStep = 'game';
    } else if (st.phase === 'results' && lastStep !== 'final') {
      [523, 659, 784, 1046].forEach((f, i) => beep(f, .18, 'square', i * .14));
      lastStep = 'final';
    } else if (!g) lastStep = '';
    render();
    settingsUI();
    $('#version').textContent = 'RetroHubby ' + st.version;
    // A newer version: a pill in the top bar; progress and check results under Settings too.
    const u = st.update || {};
    $('#updBtn').hidden = !u.version;
    $('#updBtn').textContent = u.version ? (u.status || t('update_ready', {version: u.version}) + ' · ' + t('update_now')) : '';
    $('#updStatus').textContent = u.status || '';
  }

  function tick() {
    const left = Math.max(0, (deadline - performance.now()) / 1000);
    document.querySelectorAll('[data-count]').forEach(el => { el.textContent = Math.ceil(left); });
    document.querySelectorAll('[data-bar]').forEach(el => {
      el.style.width = Math.min(100, left / Number(el.dataset.bar) * 100) + '%';
    });
    const m = S && S.phase === 'game' && module();
    if (m && m.host.tick) m.host.tick(ctx);
  }
  setInterval(tick, 50);

  // --- settings -------------------------------------------------------------
  function seg(el, values, current, label, key) {
    el.replaceChildren(...values.map(v => h('button' + (v === current ? '.on' : ''), {
      onclick: () => sock.send({t: 'settings', values: {[key]: v}})}, label(v))));
  }
  function settingsUI() {
    if (!S) return;
    seg($('#setLang'), ['en', 'pl'], S.settings.lang, v => v === 'en' ? 'English' : 'Polski', 'lang');
    seg($('#setRounds'), [3, 5, 8], S.settings.rounds, String, 'rounds');
    seg($('#setMax'), [8, 10, 12, 14, 16], S.settings.max_players, String, 'max_players');
    seg($('#setVolume'), [0, 25, 50, 75, 100], S.settings.volume, v => v ? String(v) : t('off'), 'volume');
    seg($('#setScale'), [100, 115], S.settings.scale, v => v + '%', 'scale');
    seg($('#setMotion'), [true, false], S.settings.motion, v => t(v ? 'on' : 'off'), 'motion');
    // Bigger text for a TV across the room; calm screen without animations.
    document.body.classList.toggle('still', !S.settings.motion);
  }
  $('#setBtn').onclick = () => { $('#settings').hidden = false; };
  $('#checkBtn').onclick = () => sock.send({t: 'check_updates'});
  $('#updBtn').onclick = () => sock.send({t: 'update'});
  $('#closeSet').onclick = () => { $('#settings').hidden = true; };
  $('#settings').onclick = e => { if (e.target.id === 'settings') $('#settings').hidden = true; };
  document.addEventListener('keydown', e => { if (e.key === 'Escape') $('#settings').hidden = true; });
  $('#fsBtn').onclick = () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
  };
  // Stop a game halfway (or a whole marathon) and go back to the lobby.
  $('#endBtn').onclick = () => { if (confirm(t('end_confirm'))) sock.send({t: 'lobby'}); };
  $('#quitBtn').onclick = () => {
    if (!confirm(t('quit_confirm'))) return;
    quitting = true;
    sock.send({t: 'quit'});
    sock.stop();
    $('#settings').hidden = true;
    $('#stage').replaceChildren(h('section.bye', null, h('h1.pixel', null, 'RetroHubby'), h('p.muted', null, t('quit_done'))));
  };

  // --- start ----------------------------------------------------------------
  RH.loadTexts().then(() => {
    RH.setLang('en');
    if (params.get('settings') === '1') $('#settings').hidden = false;
    sock = RH.socket(
      () => sock.send({t: 'host', token}),
      msg => {
        if (msg.t === 'state') onState(msg);
        else if (msg.t === 'frame') { const m = S && S.phase === 'game' && module(); if (m && m.host.frame) m.host.frame(msg); }
        else if (msg.t === 'avatar') { if (msg.data) avatars[msg.id] = msg.data; else delete avatars[msg.id]; if (S) render(); }
        else if (msg.t === 'error' && msg.code === 'auth') {
          sock.stop();
          $('#stage').replaceChildren(h('section.bye', null, h('h1.pixel', null, 'RetroHubby'), h('p.err', null, '403')));
        }
      },
      up => { $('#lost').hidden = up || quitting; });
  });
})();
