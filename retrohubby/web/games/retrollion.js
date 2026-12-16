// Retrollion: the rarer your right answer, the deeper you dive.
'use strict';
(() => {
  const {t, h, pick} = RH;
  const MAX = 7000;
  const tierName = i => t('rl_tier_' + i);

  // The ocean: a pixel water column with a depth scale and every diver at their depth.
  function ocean(g, c) {
    const marks = [0, 1000, 2000, 3000, 4000, 5000, 6000, 7000];
    const ids = g.players, n = ids.length;
    return h('div.ocean', null,
      h('div.scale', null, marks.map(m => h('span.mono', {style: {top: (4 + m / MAX * 92) + '%'}}, m + ' m'))),
      h('div.water', null,
        h('div.waves'),
        ids.map((id, k) => {
          const p = c.player(id), depth = g.scores[id] || 0;
          return h('div.diver', {style: {left: ((k + .5) / n * 100) + '%', top: (4 + Math.min(1, depth / MAX) * 92) + '%'}},
            c.av(p, n > 8 ? 26 : 38), h('span.mono', null, depth + ' m'));
        })));
  }

  let lastKey = '';
  const host = {
    onState(g, c) {
      const key = g.round + g.step;
      if (key !== lastKey) {
        if (g.step === 'reveal') {
          const best = Math.max(0, ...Object.values(g.results || {}).map(r => r.tier));
          if (best >= 4) c.fanfare(); else c.beep(330, .2, 'triangle');
        } else c.beep(523, .08, 'triangle');
      }
      lastKey = key;
    },
    view(g, c) {
      const head = h('div.rlhead', null, h('span.muted.pixel.small', null, t('rl_dive', {n: g.round, m: g.rounds})),
        h('h1.question', null, pick(g.question)));
      if (g.step === 'answer') {
        return h('div.rl', null, h('div.rlmain', null, head, h('p.rule', null, t('rl_rule')),
          h('div.tierkey', null, g.tiers.map((_, i) => h('span.tier.t' + i, null, tierName(i) + ' · ' + g.points[i]))),
          h('div.bar.wide', null, h('i', {'data-bar': '25'})), c.answered(g)), ocean(g, c));
      }
      const rows = Object.keys(g.results).map(Number).sort((a, b) => g.results[b].tier - g.results[a].tier);
      return h('div.rl', null, h('div.rlmain', null, head,
        h('div.rlanswers' + (rows.length > 6 ? '.many' : ''), null, rows.length ? rows.map(id => {
          const r = g.results[id], p = c.player(id);
          return h('div.rlrow.pop.t' + r.tier, null, c.av(p, rows.length > 6 ? 26 : 34), h('b', null, p.name), h('span.ans', null, pick(r.text)),
            h('span.tier.t' + r.tier, null, tierName(r.tier) + (r.shared ? ' ⇣' : '')), h('span.pixel.m', null, '+' + r.metres + ' m'));
        }) : h('p.muted', null, t('rl_nobody'))),
        g.missed.length ? h('p.dim', null, t('rl_missed') + ' ', h('span.red', null, g.missed.map(pick).join(' · '))) : null,
        rows.some(id => g.results[id].shared) ? h('p.dim.small', null, t('rl_shared')) : null,
        h('p.dim', null, c.withCount('next_in'))), ocean(g, c));
    },
  };

  const phone = {
    view(g, c) {
      const depth = h('div.wallet', null, c.round(g), h('span.pixel.depth', null, g.depth + ' m'));
      if (g.step === 'answer') {
        if (g.locked) {
          return h('section.zone.locked', null, h('h1.pixel', null, t('locked')), h('p.big', null, pick(g.locked)),
            h('p.muted', null, t('rl_wait')));
        }
        const input = h('input.textin', {id: 'rlInput', maxlength: 40, autocomplete: 'off', autocapitalize: 'off',
          placeholder: t('rl_placeholder'), 'aria-label': t('rl_placeholder')});
        return h('section.ask', null, depth, h('p.q', null, pick(g.question)), h('p.dim.small', null, t('rl_phone_rule')),
          g.refused ? h('p.err', null, t('rl_refused', {a: g.refused})) : null,
          h('form.askform', {onsubmit: e => { e.preventDefault(); if (input.value.trim()) { c.send({t: 'input', text: input.value.trim()}); input.value = ''; } }},
            input, h('button.btn.primary.big', {type: 'submit'}, t('rl_send'))));
      }
      const r = g.result;
      if (!r) return h('section.zone.reveal', null, depth, h('h1.pixel', null, t('rl_no_answer')), h('p.muted', null, t('your_total_m', {n: g.depth})));
      return h('section.zone.reveal', null,
        h('p.big', null, pick(r.text)),
        h('h1.pixel.pop.tiername.t' + r.tier, null, tierName(r.tier)),
        r.shared ? h('p.muted', null, t('rl_shared_phone')) : null,
        h('p.pixel.pts', null, '+' + r.metres + ' m'), h('p.muted', null, t('your_total_m', {n: g.depth})));
    },
  };
  RH.games.retrollion = {host, phone};
})();
