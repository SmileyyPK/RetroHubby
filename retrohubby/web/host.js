// Host screen: lobby with QR, the game on the big screen, results.
'use strict';
(() => {
  const {t, h, $, num} = RH;
  const params = new URLSearchParams(location.hash.slice(1));
  const token = params.get('token') || '';
  const TITLES = {reaction: 'Reaction', decoy: 'Decoys', seven: 'Seven', mash: 'Mash'};
  const GAMES = [{id: 'reflex', title: 'Reflex Rush', desc: 'reflex_desc'}];
  let S = null, avatars = {}, sock = null, lastQR = '', qrCanvas = null;
  let deadline = 0, sevenStart = 0, lastSignal = -1, lastStep = '', audio = null, quitting = false;

  // --- sound ----------------------------------------------------------------
  function beep(freq, dur, type, delay) {
    if (!S || !S.settings.sound) return;
    try {
      audio = audio || new (window.AudioContext || window.webkitAudioContext)();
      const o = audio.createOscillator(), g = audio.createGain(), at = audio.currentTime + (delay || 0);
      o.type = type || 'square'; o.frequency.value = freq;
      g.gain.setValueAtTime(.08, at); g.gain.exponentialRampToValueAtTime(.0001, at + dur);
      o.connect(g).connect(audio.destination); o.start(at); o.stop(at + dur);
    } catch (e) { /* no audio device */ }
  }
  document.addEventListener('pointerdown', () => { if (audio && audio.state === 'suspended') audio.resume(); });

  // --- helpers --------------------------------------------------------------
  const player = id => (S.players.find(p => p.id === id) || {id, name: '?', color: '#63636c'});
  const av = (p, size) => RH.avatar(p, avatars[p.id], size);
  function fmt(kind, v) {
    if (v == null) return '';
    if (kind === 'mash') return t('taps', {v});
    if (kind === 'seven') {
      const d = (v - 7000) / 1000;
      return t('seconds', {v: num(v / 1000, 2)}) + '  (' + (d >= 0 ? '+' : '−') + num(Math.abs(d), 2) + ')';
    }
    return t('ms', {v});
  }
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
    const slots = [];
    for (let i = 0; i < S.max; i++) {
      const p = S.players[i];
      if (!p) { slots.push(h('div.slot.empty', null, h('div.avatar'), h('span.dim', null, '—'))); continue; }
      slots.push(h('div.slot' + (p.ready ? '.ready' : '') + (p.connected ? '' : '.off'), null,
        av(p, 72),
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
          h('div.slots', null, slots)),
        h('div.panel.pick', null,
          h('span.muted', null, t('choose_game')),
          GAMES.map(g => h('div.gamecard.on', null, h('b.pixel', null, g.title), h('p', null, t(g.desc)))),
          h('p.dim.small', null, t('more_games')),
          h('button.btn.primary.start', {disabled: ready < S.min, onclick: () => { beep(660, .12); sock.send({t: 'start', game: 'reflex'}); }}, t('start')),
          ready < S.min ? h('p.dim.small.center', null, t('need_players', {n: S.min})) : null)));
  }

  // Players of this game with their running score; a tick once they have answered.
  function strip(g) {
    return h('div.strip', null, g.players.map(id => {
      const p = player(id), done = g.answered.includes(id);
      return h('div.chip' + (done ? '.done' : '') + (p.connected ? '' : '.off'), null, av(p, 44),
        h('div', null, h('b', null, p.name), h('span.pixel.score', null, String(g.scores[id] || 0))));
    }));
  }
  const inGame = g => g.players.filter(id => player(id).connected).length;

  function game() {
    const g = S.game, kind = g.kind;
    let center;
    if (g.step === 'intro') {
      center = h('div.intro', null,
        h('span.muted.pixel.small', null, t('get_ready')),
        h('h1.pixel.huge.pop', null, TITLES[kind]),
        h('p.rule', null, t('challenge_' + kind)),
        h('div.bar.wide', null, h('i', {'data-bar': '4'})));
    } else if (g.step === 'reveal') {
      center = h('div.reveal', null,
        h('h2.pixel', null, t('round_results')),
        h('table.rank', null, g.ranking.map(r => {
          const p = player(r.id);
          return h('tr' + (r.place === 1 ? '.first' : ''), null,
            h('td.pixel.place', null, r.place ? '#' + r.place : '–'),
            h('td', null, av(p, 52)),
            h('td.name', null, p.name),
            h('td.mono.value', null, r.fault ? h('span.err', null, t('fault_' + r.fault)) : fmt(kind, r.value)),
            h('td.pixel.pts', null, r.points ? '+' + r.points : ''),
            h('td.pixel.total', null, String(r.total)));
        })),
        h('p.dim', null, withCount('next_in')));
    } else if (kind === 'mash' && (g.step === 'count' || g.step === 'go')) {
      const max = Math.max(30, ...Object.values(g.progress));
      const progress = id => (g.answered.includes(id) && g.taps[id] != null ? g.taps[id] : g.progress[id]) || 0;
      center = h('div.mash', null,
        g.step === 'count' ? h('h1.pixel.huge.pop', null, countdown()) : h('h1.pixel.huge.red', null, t('tap') + '!'),
        h('div.bars', null, g.players.map(player).map(p => {
          const v = progress(p.id);
          return h('div.mbar', null, av(p, 40), h('div.bar', null, h('i', {style: {width: Math.min(100, v / max * 100) + '%', background: p.color}})),
            h('b.pixel', null, String(v)));
        })),
        g.step === 'go' ? h('div.bar.wide', null, h('i', {'data-bar': String(g.mash_time)})) : null);
    } else if (kind === 'seven' && g.step === 'go') {
      center = h('div.seven', null,
        h('div.clock.pixel', {id: 'seven'}, '0.00'),
        h('p.muted', null, t('answered', {n: g.answered.length, m: inGame(g)})));
    } else {
      const big = g.step === 'go' ? h('h1.pixel.huge.go.pop', null, t('go'))
        : g.step === 'fake' ? h('h1.pixel.huge.fake.pop', null, t('fake'))
          : h('h1.pixel.huge.dim.pulse', null, t('wait'));
      center = h('div.signal', null, big, h('p.muted', null, t('watch_phones')),
        h('p.dim', null, t('answered', {n: g.answered.length, m: inGame(g)})));
    }
    return h('section.game', null, center, strip(g));
  }

  function results() {
    const rows = S.final.map(r => ({...r, p: player(r.id)}));
    const podium = [rows[1], rows[0], rows[2]].filter(Boolean);
    const again = S.players.filter(p => p.ready && p.connected).length;
    const evening = [...S.players].sort((a, b) => b.evening - a.evening);
    return h('section.results', null,
      h('div.panel.final', null,
        h('h1.pixel', null, t('final')),
        h('div.podium', null, podium.map(r => h('div.step.p' + r.place, null,
          av(r.p, r.place === 1 ? 120 : 88), h('b', null, r.p.name), h('span.pixel.score', null, String(r.score)),
          h('div.block.pixel', null, '#' + r.place)))),
        rows.length > 3 ? h('ol.rest', {start: 4}, rows.slice(3).map(r => h('li', null, h('span', null, r.p.name), h('b.pixel', null, String(r.score))))) : null),
      h('div.panel.tonight', null,
        h('h2', null, t('tonight')),
        h('ol', null, evening.map(p => h('li', null, av(p, 36), h('span', null, p.name), h('b.pixel', null, String(p.evening))))),
        h('p.muted', null, t('want_again', {n: again, m: S.players.filter(p => p.connected).length})),
        h('button.btn.primary', {onclick: () => sock.send({t: 'lobby'})}, t('back_lobby'))));
  }

  // --- render loop ----------------------------------------------------------
  function render() {
    RH.setLang(S.lang);
    const g = S.game;
    $('#topMid').replaceChildren(...(S.phase === 'game' && g
      ? [h('span.pixel', null, 'Reflex Rush  ·  ' + t('round', {n: g.round, m: g.rounds}))]
      : S.phase === 'results' ? [h('span.pixel', null, 'Reflex Rush')] : []));
    const view = S.phase === 'game' && g ? game() : S.phase === 'results' ? results() : lobby();
    $('#stage').replaceChildren(view);
    tick();
  }

  function onState(st) {
    const g = st.game;
    S = st;
    if (g) {
      deadline = performance.now() + g.ends_in * 1000;
      if (g.signal !== lastSignal || g.step !== lastStep) {
        if (g.step === 'go') {
          beep(kindGoTone(g.kind), .18);
          if (g.kind === 'seven') sevenStart = performance.now();
        } else if (g.step === 'fake') beep(220, .15, 'sawtooth');
        else if (g.step === 'intro') beep(440, .08);
        else if (g.step === 'reveal') { beep(523, .1); beep(784, .16, 'square', .1); }
      }
      lastSignal = g.signal; lastStep = g.step;
    } else if (st.phase === 'results' && lastStep !== 'final') {
      [523, 659, 784, 1046].forEach((f, i) => beep(f, .18, 'square', i * .14));
      lastStep = 'final';
    } else if (!g) { lastStep = ''; lastSignal = -1; }
    render();
    settingsUI();
    $('#version').textContent = 'RetroHubby ' + st.version;
  }
  function kindGoTone(kind) { return kind === 'mash' ? 988 : 880; }

  function tick() {
    const left = Math.max(0, (deadline - performance.now()) / 1000);
    document.querySelectorAll('[data-count]').forEach(el => { el.textContent = Math.ceil(left); });
    document.querySelectorAll('[data-bar]').forEach(el => {
      el.style.width = Math.min(100, left / Number(el.dataset.bar) * 100) + '%';
    });
    const seven = document.getElementById('seven');
    if (seven) {
      const s = (performance.now() - sevenStart) / 1000;
      seven.textContent = s < 3 ? num(s, 2) : '?' + (RH.lang === 'pl' ? ',' : '.') + '??';
      seven.classList.toggle('hidden', s >= 3);
    }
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
    seg($('#setSound'), [true, false], S.settings.sound, v => t(v ? 'on' : 'off'), 'sound');
  }
  $('#setBtn').onclick = () => { $('#settings').hidden = false; };
  $('#closeSet').onclick = () => { $('#settings').hidden = true; };
  $('#settings').onclick = e => { if (e.target.id === 'settings') $('#settings').hidden = true; };
  document.addEventListener('keydown', e => { if (e.key === 'Escape') $('#settings').hidden = true; });
  $('#fsBtn').onclick = () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
  };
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
        else if (msg.t === 'avatar') { if (msg.data) avatars[msg.id] = msg.data; else delete avatars[msg.id]; if (S) render(); }
        else if (msg.t === 'error' && msg.code === 'auth') {
          sock.stop();
          $('#stage').replaceChildren(h('section.bye', null, h('h1.pixel', null, 'RetroHubby'), h('p.err', null, '403')));
        }
      },
      up => { $('#lost').hidden = up || quitting; });
  });
})();
