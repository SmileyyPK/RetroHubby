// Beat Squad: the big screen is the drum machine, every phone is one drum pad.
'use strict';
(() => {
  const {t, h} = RH;
  const COLORS = {kick: '#ff2a3d', snare: '#facc15', hat: '#38bdf8', bell: '#22c55e'};
  const SOUND = {kick: [70, .16, 'sine'], snare: [190, .1, 'sawtooth'], hat: [3200, .03, 'square'], bell: [880, .12, 'triangle']};
  const has = (pattern, s) => pattern[s % pattern.length] === 'x';
  const dots = pattern => h('div.btdots', null, [...pattern].map((x, i) => h('i' + (x === 'x' ? '.on' : '') + (i % 8 === 0 ? '.b0' : ''))));

  // --- big screen ---------------------------------------------------------------
  let G = null, zero = 0, key = '', beat = 0, C = null, canvas = null, marks = [], running = false;
  const now = () => performance.now() / 1000;

  function draw() {
    if (!canvas || !canvas.isConnected || !G || G.step !== 'play') { running = false; return; }
    const tall = Math.round(canvas.clientHeight * canvas.width / Math.max(1, canvas.clientWidth));
    if (tall && Math.abs(tall - canvas.height) > 2) canvas.height = tall;     // long name lists make the rows taller
    const ctx = canvas.getContext('2d'), parts = Object.keys(G.pattern), row = canvas.height / parts.length, w = canvas.width, line = 260;
    const pos = (now() - zero) / G.eighth, step = 82;
    ctx.clearRect(0, 0, w, canvas.height);
    for (let s = Math.max(-2 * G.count_in, Math.floor(pos - line / step)); s < pos + w / step; s++) {
      const x = line + (s - pos) * step;
      if (s <= G.steps && s % 2 === 0) { ctx.fillStyle = s % 8 === 0 ? '#3a3a41' : '#1c1c1f'; ctx.fillRect(x - 1, 0, 2, canvas.height); }
      if (s < 0 || s >= G.steps) continue;
      parts.forEach((p, i) => {
        if (!has(G.pattern[p], s)) return;
        ctx.globalAlpha = s < pos - .3 ? .25 : 1;
        ctx.fillStyle = COLORS[p]; ctx.beginPath(); ctx.arc(x, row * (i + .5), 25, 0, 7); ctx.fill();
        ctx.globalAlpha = 1;
      });
    }
    ctx.fillStyle = '#f5f5f6'; ctx.fillRect(line - 2, 0, 4, canvas.height);
    marks = marks.filter(m => now() - m.at < .5);
    marks.forEach(m => {
      const i = parts.indexOf(m.part), age = (now() - m.at) / .5;
      ctx.globalAlpha = 1 - age; ctx.lineWidth = 7; ctx.strokeStyle = m.grade === 'miss' ? '#63636c' : m.color;
      ctx.beginPath(); ctx.arc(line, row * (i + .5), 28 + 30 * age, 0, 7); ctx.stroke(); ctx.globalAlpha = 1;
    });
    requestAnimationFrame(draw);
  }

  const host = {
    onState(g, c) {
      G = g; C = c;
      const k = g.round + g.step;
      if (g.step !== 'reveal' && (k !== key || Math.abs(now() + g.beat_in - zero) > .1)) {
        zero = now() + g.beat_in;
        if (k !== key) beat = -g.count_in;
      }
      if (k !== key && g.step === 'reveal') c.fanfare();
      key = k;
    },
    // The metronome is scheduled a moment ahead on the audio clock, so it does not wobble.
    tick(c) {
      if (!G || G.step !== 'play') return;
      const at = b => zero + b * 2 * G.eighth - now();
      while (beat * 2 < G.steps && at(beat) < .25) {
        if (at(beat) > -.05) {
          const strong = ((beat % 4) + 4) % 4 === 0;
          c.beep(strong ? 1320 : 990, .05, 'square', Math.max(0, at(beat)));
          if (beat >= 0) c.beep([55, 55, 73, 65][Math.floor(beat / 4) % 4] * 2, .22, 'triangle', Math.max(0, at(beat)));
        }
        beat++;
      }
      const el = document.querySelector('.btcount');
      if (el) { const b = Math.floor((now() - zero) / G.eighth / 2); el.textContent = b < 0 ? String(Math.min(G.count_in, b + G.count_in + 1)) : ''; }
    },
    frame(f) {
      if (!C) return;
      const p = C.player(f.id);
      marks.push({part: f.part, grade: f.grade, color: p.color, at: now()});
      if (f.grade !== 'miss') C.beep(...SOUND[f.part]);
      const chip = document.querySelector('[data-drummer="' + f.id + '"]');
      if (chip) { chip.dataset.grade = f.grade; clearTimeout(chip.timer); chip.timer = setTimeout(() => { chip.dataset.grade = ''; }, 260); }
    },
    view(g, c) {
      if (g.step === 'reveal') {
        return c.rankTable(t('bt_together', {n: g.sync}), g.rows, r => t('bt_' + r.part) + ' ' + r.accuracy + '%');
      }
      const parts = Object.keys(g.pattern);
      const crew = p => g.players.filter(id => g.parts[id] === p).map(id => h('b', {'data-drummer': String(id), style: {'--c': c.player(id).color}}, c.player(id).name));
      const names = p => h('div.btpart', {style: {'--p': COLORS[p]}}, h('span.pixel', null, t('bt_' + p)), h('div.btcrew', null, crew(p)));
      if (g.step === 'intro') {
        return h('div.beat', null, h('h1.pixel.pop', null, g.bpm + ' BPM'), h('p.rule', null, t('bt_intro')),
          h('div.btlist', null, parts.map(p => h('div.btline', {style: {'--p': COLORS[p]}}, names(p), dots(g.pattern[p])))),
          h('p.dim', null, c.withCount('starts_in')));
      }
      canvas = h('canvas.btcanvas', {width: 1300, height: 110 * parts.length});
      if (!running) { running = true; requestAnimationFrame(draw); }
      return h('div.beat', null, h('div.btcount.pixel', null, ''),
        h('div.btstage', null, h('div.btnames', null, parts.map(names)), canvas),
        h('p.muted', null, t('bt_play')));
    },
  };

  // --- phone ----------------------------------------------------------------------
  let P = null, send = null, offset = null, best = 1e9, lane = null, spinning = false, timer = null, session = '';
  const ping = () => { if (send) send({t: 'input', ping: performance.now()}); };
  const server = () => offset == null ? null : performance.now() / 1000 + offset;

  function drawLane() {
    if (!lane || !lane.isConnected || !P || P.step !== 'play') { spinning = false; return; }
    const ctx = lane.getContext('2d'), w = lane.width, height = lane.height, line = w * .22, step = w / 9;
    ctx.clearRect(0, 0, w, height);
    ctx.fillStyle = '#f5f5f6'; ctx.fillRect(line - 2, 0, 4, height);
    const time = server();
    if (time != null) {
      const pos = (time - P.start) / P.eighth;
      for (let s = Math.max(0, Math.floor(pos - 3)); s < Math.min(P.steps, pos + 9); s++) {
        if (!has(P.pattern, s)) continue;
        ctx.globalAlpha = s < pos - .3 ? .25 : 1; ctx.fillStyle = COLORS[P.part];
        ctx.beginPath(); ctx.arc(line + (s - pos) * step, height / 2, height * .3, 0, 7); ctx.fill();
      }
      ctx.globalAlpha = 1;
      const b = Math.floor(pos / 2), el = document.querySelector('.btpad .count');
      if (el) el.textContent = b < 0 ? String(Math.max(1, Math.min(P.count_in, b + P.count_in + 1))) : '';
    }
    requestAnimationFrame(drawLane);
  }

  const phone = {
    onState(g, c) {
      P = g; send = c.send;
      const s = g.round + g.step;
      if (s === session) return;
      session = s;
      clearInterval(timer);
      if (g.step === 'reveal') return;
      if (g.step === 'intro') best = 1e9;       // measure again every round: clocks drift
      ping(); setTimeout(ping, 150); setTimeout(ping, 400);
      timer = setInterval(() => { if (c.S && c.S.playing && c.S.game_id === 'beat') ping(); else clearInterval(timer); }, 1500);
    },
    frame(f) {
      if (f.ping != null) {
        const back = performance.now(), trip = back - f.ping;
        if (trip < best) { best = trip; offset = f.now - (f.ping + back) / 2000; }   // the fastest trip is the most exact
        return;
      }
      const el = document.querySelector('.btgrade');
      if (!el) return;
      el.textContent = t('bt_' + f.grade); el.className = 'btgrade pixel ' + f.grade;
      clearTimeout(el.timer); el.timer = setTimeout(() => { el.textContent = ''; }, 350);
    },
    view(g, c) {
      if (g.step === 'reveal') {
        return c.revealCard(g.mine.place, t('bt_accuracy', {n: g.mine.accuracy}), g.mine.points, g.mine.total,
          h('p.muted', null, t('bt_together', {n: g.sync})));
      }
      if (g.step === 'intro') {
        return h('section.beatphone', {style: {'--p': COLORS[g.part]}}, c.round(g), h('p.muted.center', null, t('bt_your_drum')),
          h('h1.pixel.center.drum', null, t('bt_' + g.part)), dots(g.pattern), h('p.center', null, t('bt_phone')));
      }
      lane = h('canvas.btlane', {width: 700, height: 130});
      if (!spinning) { spinning = true; requestAnimationFrame(drawLane); }
      const tap = e => {
        e.preventDefault();
        const at = server();
        c.send(at == null ? {t: 'input', tap: null} : {t: 'input', tap: at});
        c.buzz(12);
      };
      return h('section.beatphone', {style: {'--p': COLORS[g.part]}}, lane,
        h('button.btpad', {onpointerdown: tap, oncontextmenu: e => e.preventDefault()},
          h('span.count.pixel', null, ''), h('b.pixel', null, t('bt_' + g.part)), h('span.btgrade.pixel', null, '')));
    },
  };

  RH.games.beat = {host, phone};
})();
