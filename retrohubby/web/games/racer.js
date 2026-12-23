// Tilt Racer: the race on the big screen, a steering wheel on every phone.
'use strict';
(() => {
  const {t, h, num} = RH;
  const K = 9;      // canvas pixels per track unit

  // --- big screen ---------------------------------------------------------------
  let G = null, C = null, canvas = null, road = null, roadKey = '', cars = new Map(), running = false, lastKey = '', last = 0, done = 0;

  function paintRoad(g) {
    road = document.createElement('canvas');
    road.width = g.size[0] * K; road.height = g.size[1] * K;
    const ctx = road.getContext('2d'), at = i => g.road[((i % g.road.length) + g.road.length) % g.road.length];
    const loop = () => { ctx.beginPath(); g.road.forEach(([x, y], i) => i ? ctx.lineTo(x * K, y * K) : ctx.moveTo(x * K, y * K)); ctx.closePath(); ctx.stroke(); };
    ctx.fillStyle = '#0c120d'; ctx.fillRect(0, 0, road.width, road.height);
    ctx.fillStyle = '#101a12';
    for (let y = 0; y < g.size[1]; y += 8) for (let x = (y / 8 % 2) * 8; x < g.size[0]; x += 16) ctx.fillRect(x * K, y * K, 8 * K, 8 * K);
    ctx.lineJoin = 'round';
    ctx.lineWidth = (g.half * 2 + 1.6) * K; ctx.strokeStyle = '#f5f5f6'; loop();
    ctx.setLineDash([2.5 * K, 2.5 * K]); ctx.strokeStyle = '#ff2a3d'; loop(); ctx.setLineDash([]);
    ctx.lineWidth = g.half * 2 * K; ctx.strokeStyle = '#232328'; loop();
    ctx.setLineDash([2 * K, 3 * K]); ctx.lineWidth = .3 * K; ctx.strokeStyle = '#4a4a53'; loop(); ctx.setLineDash([]);
    const place = (i, fn) => {
      const [x, y] = at(i), [nx, ny] = at(i + 1);
      ctx.save(); ctx.translate(x * K, y * K); ctx.rotate(Math.atan2(ny - y, nx - x)); fn(); ctx.restore();
    };
    place(0, () => { for (let r = 0; r < 2; r++) for (let q = 0; q < 10; q++) { ctx.fillStyle = (r + q) % 2 ? '#f5f5f6' : '#070708'; ctx.fillRect((r - 1) * K, (q - 5) * g.half / 5 * K, K, g.half / 5 * K); } });
    g.pads.forEach(i => place(i, () => {
      ctx.strokeStyle = '#facc15'; ctx.lineWidth = .7 * K;
      [-2, 0, 2].forEach(x => { ctx.beginPath(); ctx.moveTo((x - 1) * K, -2.6 * K); ctx.lineTo((x + 1) * K, 0); ctx.lineTo((x - 1) * K, 2.6 * K); ctx.stroke(); });
    }));
  }

  function take(list) {
    list.forEach(([id, x, y, a, lap, boost]) => {
      const c = cars.get(id);
      if (!c || Math.hypot(c.x - x, c.y - y) > 8) cars.set(id, {x, y, a, tx: x, ty: y, ta: a, lap, boost});
      else Object.assign(c, {tx: x, ty: y, ta: a, lap, boost});
    });
  }
  function draw(time) {
    if (!canvas || !canvas.isConnected || !G || G.step === 'reveal') { running = false; return; }
    const ctx = canvas.getContext('2d'), k = 1 - Math.exp(-Math.min(100, time - last) / 45);
    last = time;
    ctx.drawImage(road, 0, 0);
    const small = cars.size > 8;
    cars.forEach((c, id) => {
      c.x += (c.tx - c.x) * k; c.y += (c.ty - c.y) * k; c.a += (c.ta - c.a) * k;
      const p = C.player(id);
      ctx.save(); ctx.translate(c.x * K, c.y * K); ctx.rotate(c.a);
      if (c.boost) { ctx.fillStyle = '#facc15'; ctx.fillRect(-3.6 * K, -.5 * K, 2 * K, K); }
      ctx.fillStyle = '#070708'; ctx.fillRect(-1.9 * K, -1.25 * K, 3.8 * K, 2.5 * K);
      ctx.fillStyle = p.color; ctx.fillRect(-1.6 * K, -.95 * K, 3.2 * K, 1.9 * K);
      ctx.fillStyle = '#070708'; ctx.fillRect(.1 * K, -.7 * K, .8 * K, 1.4 * K);
      ctx.restore();
      ctx.font = '700 ' + (small ? 15 : 19) + 'px "Space Grotesk", sans-serif'; ctx.textAlign = 'center';
      ctx.lineWidth = 4; ctx.strokeStyle = '#070708'; ctx.fillStyle = '#f5f5f6';
      ctx.strokeText(p.name, c.x * K, (c.y - 2.4) * K); ctx.fillText(p.name, c.x * K, (c.y - 2.4) * K);
    });
    requestAnimationFrame(draw);
  }

  const host = {
    onState(g, c) {
      G = g; C = c;
      const key = g.round + g.step;
      if (key !== lastKey) {
        if (g.step === 'intro') { cars = new Map(); done = 0; [0, 1, 2].forEach(i => c.beep(440, .12, 'square', g.ends_in - 3 + i)); }
        else if (g.step === 'play') c.beep(880, .35); else c.fanfare();
      }
      if (g.answered.length > done) c.beep(1046, .2);
      done = g.answered.length; lastKey = key;
      if (roadKey !== g.track) { roadKey = g.track; paintRoad(g); }
      take(g.cars);
    },
    frame(f) {
      take(f.cars);
      const el = document.querySelector('[data-left]');
      if (el) el.textContent = f.left;
      document.querySelectorAll('[data-lap]').forEach(e => { const c = cars.get(Number(e.dataset.lap)); if (c) e.textContent = c.lap + '/' + G.laps; });
    },
    view(g, c) {
      if (g.step === 'reveal') {
        return c.rankTable(t('tr_result', {name: g.track}), g.rows, r => r.time != null ? num(r.time, 1) + ' s' : t('tr_done', {n: r.done}));
      }
      canvas = h('canvas.trcanvas', {width: g.size[0] * K, height: g.size[1] * K});
      if (!running) { running = true; requestAnimationFrame(draw); }
      return h('div.racer' + (g.players.length > 8 ? '.many' : ''), null, h('div.trhead', null,
        h('span.pixel', null, g.track), h('span.muted', null, t(g.step === 'intro' ? 'tr_intro' : 'tr_play', {n: g.laps})),
        g.step === 'intro' ? h('b.pixel.red', null, c.countdown()) : h('b.pixel.red', {'data-left': '1'}, String(Math.ceil(g.ends_in)))),
      canvas,
      g.players.length > 8 ? null : h('div.trlaps', null, g.players.map(id => h('span', {style: {'--c': c.player(id).color}}, h('i'), c.player(id).name + ' ',
        g.answered.includes(id) ? h('b.pixel', null, '#' + (g.answered.indexOf(id) + 1)) : h('b.mono', {'data-lap': String(id)}, '1/' + g.laps)))));
    },
  };

  // --- phone ----------------------------------------------------------------------
  // Tilting works only where the browser hands out the sensor (many do not on a plain Wi-Fi address);
  // sliding a thumb left and right always works.
  let send = null, steer = 0, sent = null, sentAt = 0, live = false, ctx = null, tilt = null, useTilt = true, finger = null, origin = 0, rerender = null;
  const clamp = v => Math.max(-1, Math.min(1, v));
  function show() {
    const wheel = document.querySelector('.trwheel');
    if (wheel) wheel.style.transform = 'rotate(' + steer * 90 + 'deg)';
  }
  function set(value) { steer = Math.abs(value) < .06 ? 0 : clamp(value); show(); }
  setInterval(() => {
    if (live && !(ctx.S && ctx.S.playing && ctx.S.game_id === 'racer')) live = false;      // the host ended the game
    if (!live || !send) return;
    const v = Math.round(steer * 50) / 50, now = performance.now();
    if (v === sent && now - sentAt < 600) return;
    send({t: 'input', steer: v}); sent = v; sentAt = now;
  }, 50);
  window.addEventListener('deviceorientation', e => {
    if (e.gamma == null || e.beta == null) return;
    const first = tilt == null, turn = (screen.orientation && screen.orientation.angle) || Number(window.orientation) || 0;
    tilt = turn === 90 ? e.beta : turn === 270 || turn === -90 ? -e.beta : e.gamma;
    if (first && live && rerender) rerender(true);
    if (live && useTilt && finger == null) set(tilt / 32);
  });
  const start = e => { e.preventDefault(); if (finger != null) return; finger = e.pointerId; origin = e.clientX; };
  window.addEventListener('pointermove', e => { if (e.pointerId === finger) set((e.clientX - origin) / (Math.min(window.innerWidth, 500) * .28)); });
  const end = e => { if (e.pointerId === finger) { finger = null; set(0); } };
  window.addEventListener('pointerup', end);
  window.addEventListener('pointercancel', end);

  const phone = {
    onState(g, c) { ctx = c; live = g.step !== 'reveal' && !g.place; if (!live) { finger = null; steer = 0; sent = null; } },
    view(g, c) {
      send = c.send; rerender = c.render;
      if (g.step === 'reveal') {
        const m = g.mine;
        return c.revealCard(m.place, m.time != null ? num(m.time, 1) + ' s' : t('tr_done', {n: m.done}), m.points, m.total);
      }
      if (g.place) return h('section.zone.locked', null, h('h1.pixel.pop', null, '#' + g.place), h('p', null, t('tr_finished')));
      const color = c.S.me.color;
      // iPhones ask for the motion sensor once, after a tap.
      const ask = window.DeviceOrientationEvent && DeviceOrientationEvent.requestPermission && tilt == null
        ? h('button.btn.ghost.small.trmode', {onclick: () => DeviceOrientationEvent.requestPermission().catch(() => {})}, t('tr_allow')) : null;
      setTimeout(show, 0);
      return h('section.racerphone', {style: {'--c': color}},
        h('div.strikebar', null, c.round(g), tilt != null
          ? h('button.btn.ghost.small.trmode', {onclick: () => { useTilt = !useTilt; set(0); c.render(true); }}, t(useTilt ? 'tr_use_touch' : 'tr_use_tilt')) : ask),
        h('div.trzone', {onpointerdown: start, oncontextmenu: e => e.preventDefault()},
          h('div.trwheel', null, h('i'), h('i'), h('i')),
          h('p.muted.center', null, t(tilt != null && useTilt ? 'tr_tilt' : 'tr_slide')),
          h('div.trarrows', null, h('b', null, '◀'), h('b', null, '▶'))));
    },
  };

  RH.games.racer = {host, phone};
})();
