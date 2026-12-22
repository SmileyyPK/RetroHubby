// One Brush: the shared canvas on the big screen, one direction (or the colour) on every phone.
'use strict';
(() => {
  const {t, h, pick} = RH;
  const COLORS = ['#ff2a3d', '#38bdf8'], SOFT = ['#7a2029', '#1d5876'];
  const ARROWS = {up: '▲', down: '▼', left: '◀', right: '▶'};
  const SIZE = 800, U = SIZE / 100;

  // --- big screen ---------------------------------------------------------------
  let canvas = null, trail = [], shape = [], split = null, color = 0, step = '', lastKey = '';

  function path(ctx, points) {
    ctx.beginPath();
    points.forEach(([x, y], i) => i ? ctx.lineTo(x * U, y * U) : ctx.moveTo(x * U, y * U));
    ctx.stroke();
  }
  function draw() {
    if (!canvas) { canvas = document.createElement('canvas'); canvas.width = canvas.height = SIZE; canvas.className = 'obcanvas'; }
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, SIZE, SIZE);
    ctx.lineCap = ctx.lineJoin = 'round';
    // the line to follow: a wide soft track with a dotted centre, in one or two colours
    const parts = split == null ? [shape] : [shape.slice(0, split + 1), shape.slice(split)];
    ctx.lineWidth = 9 * U; ctx.strokeStyle = '#1c1c1f';
    path(ctx, shape);
    ctx.lineWidth = 1.1 * U; ctx.setLineDash([.1, 2.6 * U]);
    parts.forEach((p, i) => { ctx.strokeStyle = SOFT[i]; path(ctx, p); });
    ctx.setLineDash([]);
    // paint
    ctx.lineWidth = 4 * U;
    for (let i = 1; i < trail.length;) {
      const c = trail[i][2], part = [trail[i - 1]];
      while (i < trail.length && trail[i][2] === c) part.push(trail[i++]);
      ctx.strokeStyle = COLORS[c];
      path(ctx, part);
    }
    if (step === 'reveal' || !trail.length) return;
    const [x, y] = trail[trail.length - 1];
    ctx.beginPath(); ctx.arc(x * U, y * U, 3 * U, 0, 7);
    ctx.fillStyle = COLORS[color]; ctx.fill();
    ctx.lineWidth = .8 * U; ctx.strokeStyle = '#f5f5f6'; ctx.stroke();
  }
  function light(lit) {
    document.querySelectorAll('[data-dir]').forEach(el => el.classList.toggle('lit', lit.includes(el.dataset.dir)));
  }

  const host = {
    onState(g, c) {
      const key = g.round + g.step;
      if (key !== lastKey) {
        if (g.step === 'reveal') { if (g.result.stars) c.fanfare(); else c.beep(150, .5, 'sawtooth'); }
        else if (g.step === 'play') c.beep(660, .1);
      } else if (g.color !== color) c.beep(g.color ? 520 : 440, .08);
      lastKey = key;
      trail = g.trail; shape = g.shape; split = g.split; color = g.color; step = g.step;
    },
    // Light messages between full states: only the new piece of the trail.
    frame(f) {
      trail.push(...f.add);
      draw();
      light(f.lit);
      const el = document.querySelector('[data-cover]');
      if (el) el.textContent = f.cover + '%';
    },
    view(g, c) {
      draw();
      const team = job => h('div.obteam.' + job + (g.lit.includes(job) ? '.lit' : ''), {'data-dir': job},
        h('b', null, ARROWS[job]),
        h('span', null, g.jobs[job].map(id => h('i', {style: {'--c': c.player(id).color}}, c.player(id).name))));
      const r = g.result;
      return h('div.onebrush', null,
        h('div.obboard' + (g.players.length > 8 ? '.many' : ''), null,
          team('up'), team('left'), h('div.obframe.panel', null, canvas), team('right'), team('down')),
        h('div.obside', null, r
          ? [h('span.muted', null, pick(r.name)),
            h('div.obstars.pixel.pop', null, [0, 1, 2].map(i => h('i' + (i < r.stars ? '.on' : ''), null, '★'))),
            h('h1.pixel', null, r.percent + '%'),
            h('p.muted', null, t('ob_cover', {n: r.cover}), h('br'), t('ob_neat', {n: r.neat})),
            h('p.pixel.pts', null, t('pr_gain', {n: r.gain}))]
          : g.step === 'intro'
            ? [h('h1.pixel.pop', null, t('ob_shape', {n: g.round})), h('p', null, t('ob_intro')),
              g.colors > 1 ? h('p', null, t('ob_intro_color')) : null,
              h('p.dim', null, c.withCount('starts_in'))]
            : [h('div.timer.pixel', null, c.countdown()),
              h('h1.pixel', {'data-cover': '1'}, g.cover + '%'),
              h('p.muted', null, t('ob_follow'))],
          g.colors > 1 && !r ? h('div.obcolor', null, h('i', {style: {background: COLORS[g.color]}}),
            h('span', null, t('ob_color_by', {name: g.jobs.color.map(id => c.player(id).name).join(', ')}))) : null));
    },
  };

  // --- phone ----------------------------------------------------------------------
  // Fingers on the buttons: pointer id -> direction. The phone repeats what it holds, so the brush
  // stops by itself when the phone disappears.
  const fingers = new Map();
  let send = null, repeat = null, sent = '';
  function report(force) {
    const hold = [...new Set(fingers.values())].sort(), key = hold.join();
    if (send && (force || key !== sent)) send({t: 'input', hold});
    sent = key;
    clearInterval(repeat);
    repeat = hold.length ? setInterval(() => send({t: 'input', hold}), 500) : null;
    document.querySelectorAll('.obkey[data-key]').forEach(el => el.classList.toggle('down', hold.includes(el.dataset.key)));
  }
  const lift = e => { if (fingers.delete(e.pointerId)) report(); };
  const liftAll = () => { if (fingers.size) { fingers.clear(); report(); } };
  window.addEventListener('pointerup', lift);
  window.addEventListener('pointercancel', lift);
  window.addEventListener('blur', liftAll);
  document.addEventListener('visibilitychange', () => { if (document.hidden) liftAll(); });

  const phone = {
    onState(g) { if (g.step !== 'play') liftAll(); },
    view(g, c) {
      send = c.send;
      if (g.step === 'reveal') {
        const r = g.result;
        return h('section.zone.reveal', null,
          h('div.obstars.pixel.pop', null, [0, 1, 2].map(i => h('i' + (i < r.stars ? '.on' : ''), null, '★'))),
          h('p.big', null, pick(r.name) + ' · ' + r.percent + '%'),
          h('p.pixel.pts', null, t('your_points', {n: r.gain})),
          h('p.muted', null, t('your_total', {n: g.total || 0})));
      }
      const live = g.step === 'play';
      const key = job => job === 'color'
        ? h('button.obkey.color', {disabled: !live, style: {'--k': COLORS[g.color]}, oncontextmenu: e => e.preventDefault(),
          onclick: () => { c.send({t: 'input', swap: true}); c.buzz(20); }}, h('b', null, '●'), h('span.pixel', null, t('ob_swap')))
        : h('button.obkey' + ([...fingers.values()].includes(job) ? '.down' : ''), {'data-key': job, disabled: !live, oncontextmenu: e => e.preventDefault(),
          onpointerdown: e => { e.preventDefault(); fingers.set(e.pointerId, job); report(); c.buzz(15); }},
        h('b', null, ARROWS[job]), h('span.pixel', null, t('ob_' + job)));
      return h('section.brushphone', null,
        h('div.strikebar', null, c.round(g), live ? h('span.mono.timer', {'data-count': '1'}) : null),
        h('p.muted.center', null, t(!live ? 'ob_yours' : g.jobs.includes('color') ? 'ob_tap' : 'ob_hold')),
        h('div.obkeys', null, g.jobs.map(key)));
    },
  };

  RH.games.brush = {host, phone};
})();
