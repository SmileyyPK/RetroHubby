// Sketch Relay: draw, guess, draw, guess… then replay every chain on the big screen.
'use strict';
(() => {
  const {t, h, pick} = RH;
  const INKS = ['#070708', '#ff2a3d', '#2563eb', '#16a34a', '#f59e0b', '#a855f7'];
  const PAPER = '#f5f5f6', SIZE = 320;

  // --- big screen ---------------------------------------------------------------
  let lastKey = '';
  const host = {
    onState(g, c) {
      const key = g.step + g.stage + (g.chain_no || '');
      if (key !== lastKey) { if (g.step === 'show') c.fanfare(); else c.beep(440, .08); }
      lastKey = key;
    },
    view(g, c) {
      if (g.step === 'draw' || g.step === 'guess') {
        return h('div.sk', null,
          h('span.muted.pixel.small', null, t('sk_stage', {n: g.stage, m: g.stages})),
          h('h1.pixel.huge.pop', null, g.step === 'draw' ? t('sk_draw_big') : t('sk_guess_big')),
          h('p.rule', null, t(g.step === 'draw' ? 'sk_draw_host' : 'sk_guess_host')),
          h('div.bar.wide', null, h('i', {'data-bar': g.step === 'draw' ? '60' : '25'})), c.answered(g));
      }
      const ch = g.chain, owner = c.player(ch.owner);
      const cards = [h('div.skcard.prompt', null, h('span.muted.small', null, t('sk_word', {name: owner.name})), h('b', null, pick(ch.prompt)))];
      ch.items.forEach((it, i) => {
        const who = c.player(it.by);
        const by = h('div.by', null, c.av(who, 28), h('span', null, who.name));
        cards.push(h('span.arrow', null, '→'));
        if (it.kind === 'draw') {
          cards.push(h('div.skcard.drawing', {style: {animationDelay: (i * .6) + 's'}},
            it.value ? h('img', {src: it.value, alt: ''}) : h('div.blank', null, t('sk_nothing')), by));
        } else {
          cards.push(h('div.skcard.guess' + (it.right ? '.right' : ''), {style: {animationDelay: (i * .6) + 's'}},
            h('b', null, it.value || t('sk_nothing')), by));
        }
      });
      const gained = Object.keys(ch.gained);
      return h('div.sk.show', null,
        h('span.muted.pixel.small', null, t('sk_chain', {n: g.chain_no, m: g.chains})),
        h('div.chain', null, cards),
        gained.length ? h('div.votes', null, gained.map(k => {
          const p = c.player(Number(k));
          return h('div.vote.right', null, c.av(p, 32), h('span', null, p.name), h('b.pixel', null, '+' + ch.gained[k]));
        })) : null);
    },
  };

  // --- phone ----------------------------------------------------------------------
  // The drawing pad survives re-renders within one step, so strokes are never lost.
  let padKey = '', pad = null;
  function makePad() {
    const canvas = h('canvas.sketchpad', {width: SIZE, height: SIZE});
    const ctx = canvas.getContext('2d');
    const strokes = [];
    let ink = INKS[0], width = 6, current = null;
    function paint() {
      ctx.fillStyle = PAPER; ctx.fillRect(0, 0, SIZE, SIZE);
      ctx.lineCap = ctx.lineJoin = 'round';
      for (const s of strokes) {
        ctx.strokeStyle = s.ink; ctx.lineWidth = s.width; ctx.beginPath();
        s.points.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y + .01)));
        if (s.points.length === 1) ctx.lineTo(s.points[0][0] + .01, s.points[0][1]);
        ctx.stroke();
      }
    }
    const at = e => { const r = canvas.getBoundingClientRect(); return [(e.clientX - r.left) * SIZE / r.width, (e.clientY - r.top) * SIZE / r.height]; };
    canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); current = {ink, width, points: [at(e)]}; strokes.push(current); paint(); });
    canvas.addEventListener('pointermove', e => { if (current) { current.points.push(at(e)); paint(); } });
    ['pointerup', 'pointercancel'].forEach(n => canvas.addEventListener(n, () => { current = null; }));
    paint();
    const inks = INKS.map(c => h('button.swatch' + (c === ink ? '.on' : ''), {style: {background: c}, 'aria-label': c, onclick: e => {
      ink = c; inks.forEach(s => s.classList.remove('on')); e.currentTarget.classList.add('on'); }}));
    const sizes = [3, 6, 14].map(w => h('button.size' + (w === width ? '.on' : ''), {'aria-label': String(w), onclick: e => {
      width = w; sizes.forEach(s => s.classList.remove('on')); e.currentTarget.classList.add('on'); }}, h('i', {style: {width: w + 4 + 'px', height: w + 4 + 'px'}})));
    const el = h('div.sketchwrap', null, canvas, h('div.tools', null, inks, sizes,
      h('button.btn.small.ghost', {onclick: () => { strokes.pop(); paint(); }}, t('undo')),
      h('button.btn.small.ghost', {onclick: () => { strokes.length = 0; paint(); }}, t('clear'))));
    return {el, canvas, empty: () => !strokes.length};
  }
  function exportPng(canvas) {
    let data = canvas.toDataURL('image/png');
    if (data.length > 85000) {
      const small = h('canvas', {width: 200, height: 200});
      small.getContext('2d').drawImage(canvas, 0, 0, 200, 200);
      data = small.toDataURL('image/png');
    }
    return data;
  }

  const phone = {
    view(g, c) {
      if (g.done) return h('section.zone.locked', null, h('h1.pixel', null, t('sk_passed')), h('p.muted', null, t('sk_wait')));
      if (g.step === 'draw' && g.task) {
        const key = g.round + ':' + g.stage;
        if (key !== padKey) { padKey = key; pad = makePad(); }
        const word = g.task.prompt ? pick(g.task.prompt) : g.task.text;
        return h('section.ask.sketchphone', null,
          h('span.muted', null, t('sk_stage', {n: g.stage, m: g.stages})),
          word ? h('p.q', null, t('sk_draw'), ' ', h('span.red', null, word)) : h('p.q', null, t('sk_draw_free')),
          pad.el,
          h('button.btn.primary.big', {onclick: () => { if (!pad.empty()) c.send({t: 'input', image: exportPng(pad.canvas)}); }}, t('sk_send')));
      }
      if (g.step === 'guess' && g.task) {
        const input = h('input.textin', {id: 'skInput', maxlength: 40, autocomplete: 'off', placeholder: t('sk_placeholder'), 'aria-label': t('sk_placeholder')});
        return h('section.ask', null,
          h('span.muted', null, t('sk_stage', {n: g.stage, m: g.stages})),
          h('p.q', null, t('sk_guess')),
          g.task.image ? h('img.sketchimg', {src: g.task.image, alt: ''}) : h('p.muted', null, t('sk_no_image')),
          h('form.askform', {onsubmit: e => { e.preventDefault(); if (input.value.trim()) { c.send({t: 'input', text: input.value.trim()}); input.blur(); } }},
            input, h('button.btn.primary.big', {type: 'submit'}, t('sk_send'))));
      }
      return h('section.zone.reveal', null, h('h1.pixel.pop', null, t('sk_watch')),
        h('p.pixel.pts', null, t('your_points', {n: g.gained || 0})),
        h('p.muted', null, t('your_total', {n: g.total || 0})));
    },
  };

  RH.games.sketch = {host, phone};
})();
