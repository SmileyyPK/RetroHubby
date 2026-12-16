// Ballpark: a number question, everyone guesses, then bets on the closest guess.
'use strict';
(() => {
  const {t, h, pick} = RH;

  function fmt(v, g) {
    if (v == null) return '';
    const s = g.year ? String(v) : new Intl.NumberFormat(RH.lang === 'pl' ? 'pl-PL' : 'en-US', {maximumFractionDigits: 3}).format(v);
    const unit = pick(g.unit);
    return unit ? s + ' ' + unit : s;
  }
  // "1 234,5" or "1,234.5" -> 1234.5
  function parse(text) {
    let s = String(text).replace(/[\s ']/g, '');
    if (/,\d{1,2}$/.test(s) && !s.includes('.')) s = s.replace(',', '.');
    s = s.replace(/,/g, '');
    return s === '' || isNaN(Number(s)) ? null : Number(s);
  }

  // --- big screen ---------------------------------------------------------------
  let lastStep = '';
  const host = {
    onState(g, c) {
      if (g.step !== lastStep) { if (g.step === 'reveal') c.fanfare(); else c.beep(440, .08); }
      lastStep = g.step;
    },
    view(g, c) {
      const question = h('h1.question', null, pick(g.question));
      if (g.step === 'answer') {
        return h('div.bp', null, question,
          h('p.muted', null, t('bp_answer_hint')),
          h('div.bar.wide', null, h('i', {'data-bar': '35'})), c.answered(g));
      }
      if (g.step === 'bet') {
        return h('div.bp', null, h('h2.question.small', null, pick(g.question)),
          h('p.muted', null, t('bp_bet')),
          // Up to 16 different guesses: smaller cards so they all fit.
          h('div.options' + (g.options.length > 8 ? '.many' : ''), null, g.options.map(o => h('div.option.panel', null,
            h('b.mono', null, fmt(o.value, g)),
            h('div.owners', null, o.ids.map(id => c.av(c.player(id), g.options.length > 8 ? 26 : 36)))))),
          h('div.bar.wide', null, h('i', {'data-bar': '15'})), c.answered(g));
      }
      return c.rankTable(t('round_results'), g.ranking,
        r => r.value == null ? h('span.err', null, t('bp_no_guess')) : fmt(r.value, g),
        h('div.answer', null, h('span.muted', null, pick(g.question)),
          h('b.pixel', null, fmt(g.answer, g))));
    },
  };

  // --- phone ----------------------------------------------------------------------
  const phone = {
    view(g, c) {
      if (g.step === 'answer') {
        if (g.mine != null) return h('section.zone.locked', null, h('h1.pixel', null, t('locked')), h('p.big.mono', null, fmt(g.mine, g)));
        const input = h('input.numin', {id: 'bpInput', inputmode: 'decimal', autocomplete: 'off', placeholder: t('bp_placeholder'), 'aria-label': t('bp_placeholder')});
        const send = e => {
          e.preventDefault();
          const v = parse(input.value);
          if (v == null) { input.classList.add('bad'); return; }
          c.send({t: 'input', value: v});
          input.blur();
        };
        return h('section.ask', null, c.round(g), h('p.q', null, pick(g.question)),
          h('form.askform', {onsubmit: send}, h('div.numrow', null, input, pick(g.unit) ? h('span.unit.muted', null, pick(g.unit)) : null),
            h('button.btn.primary.big', {type: 'submit'}, t('bp_send'))));
      }
      if (g.step === 'bet') {
        if (g.bet != null) return h('section.zone.locked', null, h('h1.pixel', null, t('locked')), h('p.big.mono', null, fmt(g.options[g.bet].value, g)));
        return h('section.ask', null, h('p.q.small', null, pick(g.question)), h('p.muted', null, t('bp_bet_phone')),
          h('div.choices', null, g.options.map((o, i) => h('button.choice', {onclick: () => c.send({t: 'input', choice: i})},
            h('b.mono', null, fmt(o.value, g)), h('span.muted', null, o.names.join(', '))))));
      }
      return c.revealCard(g.place, t('bp_answer') + ': ' + fmt(g.answer, g), g.points + g.bonus, g.total,
        h('div', null,
          h('p.muted', null, t('bp_your_guess') + ': ' + (g.mine == null ? '—' : fmt(g.mine, g))),
          g.bonus ? h('p.ok', null, t('bp_bet_won', {n: g.bonus})) : null));
    },
  };

  RH.games.ballpark = {host, phone, parse};
})();
