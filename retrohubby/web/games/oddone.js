// Odd One Out: one player got a different question; find them.
'use strict';
(() => {
  const {t, h, pick} = RH;
  let lastKey = '';
  const host = {
    onState(g, c) {
      const key = g.round + g.step;
      if (key !== lastKey) { if (g.step === 'reveal') c.fanfare(); else c.beep(440, .08); }
      lastKey = key;
    },
    view(g, c) {
      if (g.step === 'answer') {
        return h('div.ws', null, h('span.muted.pixel.small', null, t('oo_secret')),
          h('h1.pixel.huge.pop', null, t('oo_answer_big')), h('p.rule', null, t('oo_answer_host')),
          h('div.bar.wide', null, h('i', {'data-bar': '40'})), c.answered(g));
      }
      const reveal = g.step === 'reveal';
      const cards = g.answers.map(a => {
        const p = c.player(a.id), odd = reveal && a.id === g.odd;
        const votes = reveal ? Object.keys(g.votes).filter(k => g.votes[k] === a.id).length : 0;
        return h('div.oo' + (odd ? '.odd' : '') + (reveal && !odd ? '.dimmed' : ''), null,
          h('div.by', null, c.av(p, 34), h('b', null, p.name)), h('p', null, '“' + a.text + '”'),
          reveal && votes ? h('span.pixel.small.votes', null, '×' + votes) : null);
      });
      return h('div.ws', null,
        h('span.muted.small', null, t(reveal ? 'oo_question_was' : 'oo_question')),
        h('h2.question', null, pick(g.question)),
        h('div.oogrid' + (g.answers.length > 8 ? '.many' : ''), null, cards),
        reveal ? h('div.author.pop', null, c.av(c.player(g.odd), 64), h('div', null,
          h('span.muted', null, t('oo_odd_was')), h('b', null, c.player(g.odd).name),
          h('span.muted', null, pick(g.odd_question)),
          g.gained[g.odd] ? h('span.pixel.pts', null, '+' + g.gained[g.odd]) : null))
          : [h('p.muted', null, t('oo_vote_host')), h('div.bar.wide', null, h('i', {'data-bar': '30'})), c.answered(g)]);
    },
  };
  const phone = {
    view(g, c) {
      if (g.step === 'answer') {
        if (g.mine) return h('section.zone.locked', null, h('h1.pixel', null, t('locked')), h('p.big', null, '“' + g.mine + '”'));
        const input = h('input.textin', {id: 'ooInput', maxlength: 60, autocomplete: 'off', placeholder: t('ws_placeholder'), 'aria-label': t('ws_placeholder')});
        return h('section.ask', null, c.round(g), h('p.q', null, pick(g.question)), h('p.dim.small', null, t('oo_hint')),
          h('form.askform', {onsubmit: e => { e.preventDefault(); if (input.value.trim()) { c.send({t: 'input', text: input.value.trim()}); input.blur(); } }},
            input, h('button.btn.primary.big', {type: 'submit'}, t('ws_send'))));
      }
      if (g.step === 'vote') {
        if (g.is_odd) return h('section.zone.locked', null, h('h1.pixel.red', null, t('oo_you_odd')), h('p.big', null, t('oo_blend')));
        if (!g.can_vote) return h('section.zone.locked', null, h('p.muted', null, t('oo_no_vote')));
        if (g.vote != null) return h('section.zone.locked', null, h('h1.pixel', null, t('locked')), h('p.big', null, g.names[g.vote] || ''));
        return h('section.ask', null, h('p.q.small', null, pick(g.question)), h('p.muted', null, t('oo_vote')),
          h('div.choices', null, g.answers.filter(a => a.id !== c.S.me.id).map(a => h('button.choice', {onclick: () => c.send({t: 'input', choice: a.id})},
            h('b', null, g.names[a.id] || '?'), h('span.dim.small', null, ' “' + a.text + '”')))));
      }
      const title = g.is_odd ? t('oo_you_were') : g.vote === g.odd ? t('ws_right') : t('ws_wrong');
      return h('section.zone.reveal', null, h('h1.pixel.pop', null, title),
        h('p.big', null, t('oo_odd_named', {name: g.names[g.odd] || '?'})),
        h('p.pixel.pts', null, t('your_points', {n: g.gained || 0})), h('p.muted', null, t('your_total', {n: g.total || 0})));
    },
  };
  RH.games.oddone = {host, phone};
})();
