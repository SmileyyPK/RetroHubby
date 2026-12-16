// Who Said It?: everyone answers about themselves, then guesses who wrote each answer.
'use strict';
(() => {
  const {t, h, pick} = RH;

  // --- big screen ---------------------------------------------------------------
  let lastKey = '';
  const host = {
    onState(g, c) {
      const key = g.step + g.item;
      if (key !== lastKey) { if (g.step === 'reveal') c.fanfare(); else c.beep(440, .08); }
      lastKey = key;
    },
    view(g, c) {
      if (g.step === 'write') {
        return h('div.ws', null, h('h1.question', null, pick(g.prompt)),
          h('p.muted', null, t('ws_write')),
          h('div.bar.wide', null, h('i', {'data-bar': '60'})), c.answered(g));
      }
      const quote = h('blockquote.quote.panel', null, '“' + g.answer + '”');
      const head = [h('span.muted.pixel.small', null, t('ws_item', {n: g.item, m: g.items})),
        h('h2.question.small', null, pick(g.prompt)), quote];
      if (g.step === 'guess') {
        return h('div.ws', null, head, h('p.muted', null, t('ws_vote')),
          h('div.bar.wide', null, h('i', {'data-bar': '20'})), c.answered(g));
      }
      const author = c.player(g.author);
      return h('div.ws', null, head,
        h('div.author.pop', null, c.av(author, 96), h('div', null, h('span.muted', null, t('ws_it_was')), h('b', null, author.name),
          g.gained[g.author] ? h('span.pixel.pts', null, '+' + g.gained[g.author]) : null)),
        h('div.votes', null, Object.keys(g.votes).map(k => {
          const voter = c.player(Number(k)), right = g.votes[k] === g.author;
          return h('div.vote' + (right ? '.right' : '.wrong'), null, c.av(voter, 36), h('span', null, voter.name),
            h('span.dim', null, '→ ' + c.player(g.votes[k]).name), h('b.pixel', null, right ? '+' + g.gained[k] : '✗'));
        })));
    },
  };

  // --- phone ----------------------------------------------------------------------
  const phone = {
    view(g, c) {
      if (g.step === 'write') {
        if (g.mine) return h('section.zone.locked', null, h('h1.pixel', null, t('locked')), h('p.big', null, '“' + g.mine + '”'));
        const input = h('input.textin', {id: 'wsInput', maxlength: 80, autocomplete: 'off', placeholder: t('ws_placeholder'), 'aria-label': t('ws_placeholder')});
        return h('section.ask', null, c.round(g), h('p.q', null, pick(g.prompt)),
          h('form.askform', {onsubmit: e => {
            e.preventDefault();
            if (!input.value.trim()) return;
            c.send({t: 'input', text: input.value.trim()});
            input.blur();
          }}, input, h('button.btn.primary.big', {type: 'submit'}, t('ws_send'))));
      }
      if (g.step === 'guess') {
        if (g.is_author) return h('section.zone.locked', null, h('h1.pixel', null, t('ws_yours')), h('p.big', null, '“' + g.answer + '”'));
        if (g.vote != null) {
          const who = g.choices.find(p => p.id === g.vote);
          return h('section.zone.locked', null, h('h1.pixel', null, t('locked')), h('p.big', null, who ? who.name : ''));
        }
        return h('section.ask', null, h('p.q', null, '“' + g.answer + '”'), h('p.muted', null, t('ws_guess')),
          h('div.choices', null, g.choices.map(p => h('button.choice', {style: {borderColor: p.color}, onclick: () => c.send({t: 'input', choice: p.id})},
            h('b', null, p.name)))));
      }
      let title;
      if (g.is_author) title = t('ws_fooled', {n: g.fooled || 0});
      else title = g.vote === g.author ? t('ws_right') : t('ws_wrong');
      const author = g.choices.find(p => p.id === g.author);
      return h('section.zone.reveal', null,
        h('h1.pixel.pop', null, title),
        h('p.big', null, g.is_author ? '“' + g.answer + '”' : t('ws_was', {name: author ? author.name : '?'})),
        h('p.pixel.pts', null, t('your_points', {n: g.gained || 0})),
        h('p.muted', null, t('your_total', {n: g.total || 0})));
    },
  };

  RH.games.whosaid = {host, phone};
})();
