// PanicRoom: the lock panel on the big screen, a piece of the manual on every phone.
'use strict';
(() => {
  const {t, h, pick} = RH;
  const LETTERS = 'ABCDEF';
  const COLORS = {red: '#ff2a3d', blue: '#38bdf8', yellow: '#facc15', green: '#22c55e', white: '#f5f5f6'};

  // --- big screen ---------------------------------------------------------------
  let lastKey = '', lastStrikes = 0;
  const host = {
    onState(g, c) {
      const key = g.round + g.step;
      if (key !== lastKey) {
        if (g.step === 'reveal') { if (g.result === 'open') c.fanfare(); else c.beep(150, .5, 'sawtooth'); }
        else if (g.step === 'play') c.beep(660, .1);
      }
      if (g.strikes > lastStrikes) c.beep(110, .35, 'sawtooth');
      lastKey = key; lastStrikes = g.strikes;
    },
    view(g, c) {
      if (g.step === 'intro') {
        return h('div.intro', null, h('span.muted.pixel.small', null, t('get_ready')),
          h('h1.pixel.huge.pop', null, t('pr_room', {n: g.round})),
          h('p.rule', null, t('pr_intro')), h('div.bar.wide', null, h('i', {'data-bar': '4'})));
      }
      const p = g.panel;
      const panel = h('div.lockpanel.panel' + (g.step === 'reveal' ? '.' + g.result : ''), null,
        h('div.top', null,
          h('div.light', {style: {'--l': COLORS[p.light]}}),
          h('div.code.pixel', null, String(p.code)),
          h('div.strikes', null, Array.from({length: g.max_strikes}, (_, i) => h('i' + (i < g.strikes ? '.on' : '')))),
          g.step === 'play' ? h('div.timer.pixel', null, c.countdown()) : null),
        h('div.buttons', null, p.buttons.map((b, i) => h('div.pbtn' + (g.wrong.includes(i) ? '.wrong' : '') +
          (g.step === 'reveal' && i === g.answer ? '.right' : ''), null,
          h('div.cap', {style: {background: COLORS[b.color]}}, h('b.pixel', null, String(b.number))),
          h('span.pixel', null, LETTERS[i])))));
      if (g.step === 'reveal') {
        return h('div.panic', null, panel,
          h('h1.pixel.pop' + (g.result === 'open' ? '.ok' : '.red'), null, t(g.result === 'open' ? 'pr_open' : 'pr_locked')),
          h('p.muted', null, t('pr_rule', {n: g.rule_no, l: LETTERS[g.answer]})),
          g.gain ? h('p.pixel.pts', null, t('pr_gain', {n: g.gain})) : null);
      }
      return h('div.panic', null, panel, h('p.muted', null, t('pr_spread', {n: g.rules})));
    },
  };

  // --- phone ----------------------------------------------------------------------
  let coolTimer = null;
  const phone = {
    view(g, c) {
      if (g.step === 'intro') {
        return h('section.zone.intro', null, c.round(g), h('h1.pixel.pop', null, t('pr_room', {n: g.round})), h('p', null, t('pr_intro')));
      }
      if (g.step === 'reveal') {
        return h('section.zone.reveal', null,
          h('h1.pixel.pop', {style: {color: g.result === 'open' ? 'var(--ok)' : 'var(--red)'}}, t(g.result === 'open' ? 'pr_open' : 'pr_locked')),
          h('p.big', null, t('pr_rule', {n: g.rule_no, l: LETTERS[g.answer]})),
          h('p.pixel.pts', null, t('your_points', {n: g.gain || 0})),
          h('p.muted', null, t('your_total', {n: g.total || 0})));
      }
      const cooling = g.cool > 0;
      clearTimeout(coolTimer);
      if (cooling) coolTimer = setTimeout(() => c.render(true), g.cool * 1000 + 50);
      return h('section.ask.panicphone', null,
        h('div.strikebar', null, c.round(g), h('span.pixel.red', null, '✗'.repeat(g.strikes)), h('span.mono.timer', {'data-count': '1'})),
        h('h2', null, t('pr_manual')),
        g.rules.length ? h('ol.rules', null, g.rules.map(r => h('li', null, h('b.pixel', null, String(r.n)), h('span', null, pick(r.text)))))
          : h('p.muted', null, t('pr_none')),
        h('p.dim.small', null, t('pr_how'), ' ', t('pr_total', {n: g.total_rules})),
        h('div.pgrid', null, Array.from({length: g.buttons}, (_, i) => h('button.pbtn' + (g.wrong.includes(i) ? '.wrong' : ''),
          {disabled: cooling, onclick: () => { c.send({t: 'input', press: i}); c.buzz(30); }}, h('b.pixel', null, LETTERS[i])))),
        cooling ? h('p.err.center', null, t('pr_cool')) : null);
    },
  };

  RH.games.panic = {host, phone};
})();
