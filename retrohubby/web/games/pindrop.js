// Pin Drop: an offline world map (Natural Earth) on every phone; all pins meet on the big screen.
'use strict';
(() => {
  const {t, h, pick, num} = RH;
  const TOP = 84, BOTTOM = -58, W = 360, H = TOP - BOTTOM;    // equirectangular, one unit = one degree
  let world = null, loading = null;
  function load(then) {
    if (world) return then();
    loading = loading || fetch('world.json').then(r => r.json()).then(data => { world = data; });
    loading.then(then);
  }
  const X = lon => lon + 180, Y = lat => TOP - lat;

  // view: {x, y, k}: the map point in the top-left corner and pixels per degree.
  function drawMap(ctx, w, height, v) {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = '#0b1218'; ctx.fillRect(0, 0, w, height);
    ctx.setTransform(v.k, 0, 0, v.k, -v.x * v.k, -v.y * v.k);
    ctx.lineJoin = 'round';
    ctx.strokeStyle = '#13202a'; ctx.lineWidth = 1 / v.k;
    ctx.beginPath();
    for (let lon = -150; lon < 180; lon += 30) { ctx.moveTo(X(lon), 0); ctx.lineTo(X(lon), H); }
    for (let lat = -30; lat < 84; lat += 30) { ctx.moveTo(0, Y(lat)); ctx.lineTo(W, Y(lat)); }
    ctx.stroke();
    if (world) {
      const trace = line => line.forEach(([lon, lat], i) => i ? ctx.lineTo(X(lon), Y(lat)) : ctx.moveTo(X(lon), Y(lat)));
      ctx.beginPath(); world.land.forEach(trace);
      ctx.fillStyle = '#2b2b31'; ctx.fill('evenodd');
      ctx.strokeStyle = '#6b6b75'; ctx.lineWidth = 1.2 / v.k; ctx.stroke();
      ctx.beginPath(); world.borders.forEach(trace);
      ctx.strokeStyle = '#4a4a53'; ctx.lineWidth = 1 / v.k; ctx.stroke();
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
  }
  const project = (v, [lon, lat]) => [(X(lon) - v.x) * v.k, (Y(lat) - v.y) * v.k];
  function pin(ctx, x, y, r, color) {
    ctx.beginPath(); ctx.moveTo(x, y);
    ctx.lineTo(x - r * .8, y - r * 1.5); ctx.arc(x, y - r * 2, r, Math.PI * .8, Math.PI * .2); ctx.closePath();
    ctx.fillStyle = color; ctx.fill(); ctx.lineWidth = Math.max(1.5, r * .2); ctx.strokeStyle = '#070708'; ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y - r * 2, r * .38, 0, 7); ctx.fillStyle = '#070708'; ctx.fill();
  }
  function target(ctx, x, y, r) {
    ctx.lineWidth = r * .3;
    [['#070708', r * .6], ['#22c55e', r * .3]].forEach(([c, w]) => {
      ctx.strokeStyle = c; ctx.lineWidth = w;
      ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.stroke();
      ctx.beginPath(); ctx.arc(x, y, r * .15, 0, 7); ctx.stroke();
    });
  }

  // --- big screen ---------------------------------------------------------------
  let lastKey = '';
  function worldCanvas(g, c) {
    const canvas = h('canvas.pinmap', {width: 1440, height: H * 4}), ctx = canvas.getContext('2d'), v = {x: 0, y: 0, k: 4};
    load(() => {
      drawMap(ctx, 1440, H * 4, v);
      if (g.step !== 'reveal') return;
      const at = project(v, g.at), shown = g.rows.filter(r => r.pin);
      shown.forEach(r => {
        const [x, y] = project(v, r.pin);
        ctx.setLineDash([6, 6]); ctx.lineWidth = 2; ctx.strokeStyle = c.player(r.id).color;
        ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(...at); ctx.stroke(); ctx.setLineDash([]);
      });
      [...shown].reverse().forEach(r => pin(ctx, ...project(v, r.pin), 11, c.player(r.id).color));
      target(ctx, ...at, 13);
    });
    return canvas;
  }
  const host = {
    onState(g, c) {
      const key = g.round + g.step;
      if (key !== lastKey) { if (g.step === 'reveal') c.fanfare(); else c.beep(660, .1); }
      lastKey = key;
    },
    view(g, c) {
      if (g.step === 'answer') {
        return h('div.pindrop', null, h('span.muted', null, t('pd_find')), h('h1.pdname', null, pick(g.name)),
          worldCanvas(g, c),
          h('div.pdfoot', null, h('span.muted', null, t('pd_how')), h('span.pixel.red', null, c.countdown()), c.answered(g)));
      }
      return h('div.pindrop.done', null,
        h('h1.pdname', null, pick(g.name), h('span.muted', null, '  ' + pick(g.where))),
        h('div.pdresult', null, worldCanvas(g, c),
          h('ol.pdrows' + (g.rows.length > 8 ? '.many' : ''), null, g.rows.map(r => h('li' + (r.place === 1 ? '.first' : ''), null,
            h('i', {style: {background: c.player(r.id).color}}), h('b', null, c.player(r.id).name),
            h('span.mono.muted', null, r.km == null ? '–' : t('pd_km', {n: num(r.km)})),
            h('span.pixel.pts', null, r.points ? '+' + r.points : ''))))),
        h('p.dim', null, c.withCount('next_in')));
    },
  };

  // --- phone ----------------------------------------------------------------------
  // One canvas for the whole question: drag moves the map, a pinch or the buttons zoom, a tap drops the pin.
  let canvas = null, view = null, mine = null, question = '', send = null, onPin = null;
  const fingers = new Map();
  let moved = 0, pinch = 0;
  const dpr = () => Math.min(2, window.devicePixelRatio || 1);
  const minZoom = () => canvas.width / W;
  function clampView() {
    view.k = Math.min(Math.max(view.k, minZoom()), 40 * dpr());
    const w = canvas.width / view.k, height = canvas.height / view.k;
    view.x = Math.min(Math.max(view.x, 0), W - w);
    view.y = height >= H ? (H - height) / 2 : Math.min(Math.max(view.y, 0), H - height);
  }
  function redraw() {
    if (!canvas || !view) return;
    const ctx = canvas.getContext('2d');
    drawMap(ctx, canvas.width, canvas.height, view);
    if (mine) pin(ctx, ...project(view, mine), 10 * dpr(), '#ff2a3d');
  }
  function zoom(factor, px, py) {
    const at = [view.x + px / view.k, view.y + py / view.k];
    view.k = Math.min(Math.max(view.k * factor, minZoom()), 40 * dpr());
    view.x = at[0] - px / view.k; view.y = at[1] - py / view.k;
    clampView(); redraw();
  }
  const spread = () => { const [a, b] = [...fingers.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
  const spot = e => { const r = canvas.getBoundingClientRect(); return [(e.clientX - r.left) * dpr(), (e.clientY - r.top) * dpr()]; };
  function makeCanvas() {
    canvas = h('canvas.pinpad'); view = null;
    canvas.addEventListener('pointerdown', e => {
      try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* finger already up */ }
      if (!fingers.size) moved = 0;
      fingers.set(e.pointerId, spot(e));
      if (fingers.size === 2) { pinch = spread(); moved = 1e6; }
    });
    canvas.addEventListener('pointermove', e => {
      const before = fingers.get(e.pointerId);
      if (!before || !view) return;
      const now = spot(e);
      fingers.set(e.pointerId, now);
      if (fingers.size === 1) {
        moved += Math.hypot(now[0] - before[0], now[1] - before[1]);
        view.x -= (now[0] - before[0]) / view.k; view.y -= (now[1] - before[1]) / view.k;
        clampView(); redraw();
      } else if (fingers.size === 2) {
        const d = spread(), [a, b] = [...fingers.values()];
        if (pinch > 0) zoom(d / pinch, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
        pinch = d;
      }
    });
    canvas.addEventListener('pointerup', e => {
      const at = fingers.get(e.pointerId);
      fingers.delete(e.pointerId);
      if (!at || fingers.size || moved > 12 * dpr() || !view) return;
      const lon = view.x + at[0] / view.k - 180, lat = TOP - view.y - at[1] / view.k;
      if (lon < -180 || lon > 180 || lat < -90 || lat > 90) return;
      mine = [Math.round(lon * 100) / 100, Math.round(lat * 100) / 100];
      send({t: 'input', pin: mine});
      if (onPin) onPin();
      redraw();
    });
    canvas.addEventListener('pointercancel', e => fingers.delete(e.pointerId));
  }
  function fit() {      // the canvas takes the size of its box; the first look shows the whole height
    if (!canvas || !canvas.isConnected) return;
    const r = canvas.getBoundingClientRect(), w = Math.round(r.width * dpr()), height = Math.round(r.height * dpr());
    if (!w || !height) return;
    if (canvas.width !== w || canvas.height !== height || !view) {
      canvas.width = w; canvas.height = height;
      if (!view) { const k = Math.max(w / W, height / H); view = {k, x: X(15) - w / k / 2, y: 0}; }
      clampView();
    }
    redraw();
  }
  window.addEventListener('resize', fit);

  const phone = {
    view(g, c) {
      send = c.send;
      if (g.step === 'reveal') {
        const m = g.mine;
        return c.revealCard(m.place, m.km == null ? t('pd_nopin') : t('pd_off', {n: num(m.km)}), m.points, m.total,
          h('p.muted', null, pick(g.name) + ' · ' + pick(g.where)));
      }
      const key = g.round + '|' + g.name.en;
      if (key !== question || !canvas) { question = key; mine = null; fingers.clear(); makeCanvas(); }
      const lock = h('button.btn.primary.big', {disabled: !mine, onclick: () => c.send({t: 'input', pin: mine, lock: true})},
        t(mine ? 'pd_lock' : 'pd_tap'));
      onPin = () => { lock.disabled = false; lock.textContent = t('pd_lock'); };
      requestAnimationFrame(() => { fit(); load(redraw); });
      const middle = f => () => zoom(f, canvas.width / 2, canvas.height / 2);
      return h('section.pinphone', null,
        h('div.strikebar', null, c.round(g), h('span.mono.timer', {'data-count': '1'})),
        h('h2', null, pick(g.name)),
        h('div.pinwrap' + (g.locked ? '.locked' : ''), null, canvas,
          h('div.pinzoom', null, h('button', {'aria-label': '+', onclick: middle(1.7)}, '+'), h('button', {'aria-label': '−', onclick: middle(1 / 1.7)}, '−'))),
        g.locked ? h('p.ok.center', null, t('pd_locked')) : lock);
    },
  };

  RH.games.pindrop = {host, phone};
})();
