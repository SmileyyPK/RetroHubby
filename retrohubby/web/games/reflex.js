// Reflex Rush: big-screen signals and phone tap zone. Timing is measured on the phone.
'use strict';
(() => {
  const {t, h, num} = RH;
  const TITLES = {reaction: 'Reaction', decoy: 'Decoys', seven: 'Seven', mash: 'Mash'};

  function fmt(kind, v, signed) {
    if (v == null) return '';
    if (kind === 'mash') return t('taps', {v});
    if (kind === 'seven') {
      const s = t('seconds', {v: num(v / 1000, 2)});
      if (!signed) return s;
      const d = (v - 7000) / 1000;
      return s + '  (' + (d >= 0 ? '+' : '−') + num(Math.abs(d), 2) + ')';
    }
    return t('ms', {v});
  }

  // --- big screen ---------------------------------------------------------------
  let sevenStart = 0, lastSignal = -1, lastStep = '';
  const host = {
    onState(g, c) {
      if (g.signal !== lastSignal || g.step !== lastStep) {
        if (g.step === 'go') { c.beep(g.kind === 'mash' ? 988 : 880, .18); if (g.kind === 'seven') sevenStart = performance.now(); }
        else if (g.step === 'fake') c.beep(220, .15, 'sawtooth');
        else if (g.step === 'intro') c.beep(440, .08);
        else if (g.step === 'reveal') c.fanfare();
      }
      lastSignal = g.signal; lastStep = g.step;
    },
    tick() {
      const seven = document.getElementById('seven');
      if (!seven) return;
      const s = (performance.now() - sevenStart) / 1000;
      seven.textContent = s < 3 ? num(s, 2) : '?' + (RH.lang === 'pl' ? ',' : '.') + '??';
      seven.classList.toggle('hidden', s >= 3);
    },
    view(g, c) {
      const kind = g.kind;
      if (g.step === 'intro') {
        return h('div.intro', null,
          h('span.muted.pixel.small', null, t('get_ready')),
          h('h1.pixel.huge.pop', null, TITLES[kind]),
          h('p.rule', null, t('challenge_' + kind)),
          h('div.bar.wide', null, h('i', {'data-bar': '4'})));
      }
      if (g.step === 'reveal') {
        return c.rankTable(t('round_results'), g.ranking,
          r => r.fault ? h('span.err', null, t('fault_' + r.fault)) : fmt(kind, r.value, true));
      }
      if (kind === 'mash' && (g.step === 'count' || g.step === 'go')) {
        const max = Math.max(30, ...Object.values(g.progress));
        const progress = id => (g.answered.includes(id) && g.taps[id] != null ? g.taps[id] : g.progress[id]) || 0;
        return h('div.mash', null,
          g.step === 'count' ? h('h1.pixel.huge.pop', null, c.countdown()) : h('h1.pixel.huge.red', null, t('tap') + '!'),
          h('div.bars' + (g.players.length > 8 ? '.many' : ''), null, g.players.map(c.player).map(p => {
            const v = progress(p.id);
            return h('div.mbar', null, c.av(p, g.players.length > 8 ? 28 : 40), h('div.bar', null, h('i', {style: {width: Math.min(100, v / max * 100) + '%', background: p.color}})),
              h('b.pixel', null, String(v)));
          })),
          g.step === 'go' ? h('div.bar.wide', null, h('i', {'data-bar': String(g.mash_time)})) : null);
      }
      if (kind === 'seven' && g.step === 'go') {
        return h('div.seven', null, h('div.clock.pixel', {id: 'seven'}, '0.00'), c.answered(g));
      }
      const big = g.step === 'go' ? h('h1.pixel.huge.go.pop', null, t('go'))
        : g.step === 'fake' ? h('h1.pixel.huge.fake.pop', null, t('fake'))
          : h('h1.pixel.huge.dim.pulse', null, t('wait'));
      return h('div.signal', null, big, h('p.muted', null, t('watch_phones')), c.answered(g));
    },
  };

  // --- phone ----------------------------------------------------------------------
  let roundKey = '', goSignal = -1, goAt = 0, result = null, taps = 0, mashTimer = null, mashEnd = 0;

  function startMash(g, c) {
    taps = 0;
    mashEnd = goAt + g.mash_time * 1000;
    clearInterval(mashTimer);
    mashTimer = setInterval(() => {
      if (performance.now() >= mashEnd) {
        clearInterval(mashTimer);
        result = {value: taps};
        c.send({t: 'input', signal: g.signal, value: taps, final: true});
        c.buzz(80);
        c.render(true);
      } else c.send({t: 'input', signal: g.signal, value: taps});
    }, 250);
  }

  function tap(e, c) {
    e.preventDefault();
    const g = c.S && c.S.game;
    if (!g || result || g.done) return;
    const now = performance.now();
    if (g.step === 'wait' || g.step === 'fake') {
      if (g.kind === 'seven' || g.kind === 'mash') return;
      result = {fault: g.step === 'wait' ? 'early' : 'fake'};
      c.send({t: 'input', fault: result.fault});
      c.buzz(200);
    } else if (g.step === 'go') {
      if (g.kind === 'mash') {
        if (now > mashEnd) return;
        taps++;
        const label = document.getElementById('zoneLabel');
        if (label) label.textContent = String(taps);
        return;
      }
      result = {value: Math.round(now - goAt)};
      c.send({t: 'input', signal: g.signal, value: result.value});
      c.buzz(30);
    } else return;
    c.render(true);
  }

  const phone = {
    onState(g, c) {
      const key = g.round + ':' + g.kind;
      if (key !== roundKey) { roundKey = key; result = null; goSignal = -1; taps = 0; clearInterval(mashTimer); }
      if (g.step === 'go' && g.signal !== goSignal) {
        goSignal = g.signal;
        goAt = performance.now();
        requestAnimationFrame(() => { goAt = performance.now(); if (g.kind === 'mash') mashEnd = goAt + g.mash_time * 1000; });
        c.buzz(60);
        if (g.kind === 'mash' && !g.done) startMash(g, c);
      }
      if (g.step === 'reveal') clearInterval(mashTimer);
    },
    local() { return result; },
    view(g, c) {
      const kind = g.kind;
      if (g.step === 'intro') {
        return h('section.zone.intro', null, h('span.muted', null, t('round', {n: g.round, m: g.rounds})),
          h('h1.pixel.pop', null, TITLES[kind]), h('p', null, t('challenge_' + kind)));
      }
      if (g.step === 'reveal') {
        return c.revealCard(g.place, g.fault ? t(g.fault === 'early' ? 'early' : 'decoyed') : fmt(kind, g.value), g.points, g.total);
      }
      const fault = g.fault || (result && result.fault);
      if (fault) return h('section.zone.fault', null, h('h1.pixel', null, t(fault === 'early' ? 'early' : 'decoyed')));
      if (result || g.done) {
        return h('section.zone.locked', null, h('h1.pixel', null, t('locked')), h('p.big.mono', null, fmt(kind, result ? result.value : null)));
      }
      let cls = 'wait', label = t('wait'), sub = '';
      if (g.step === 'fake') { cls = 'fake'; label = t('fake'); }
      if (g.step === 'count') { cls = 'count'; label = ''; sub = t('get_ready'); }
      if (g.step === 'go') {
        cls = 'go';
        if (kind === 'seven') { label = t('tap'); sub = t('tap_now'); }
        else if (kind === 'mash') { label = String(taps); sub = t('tap') + '!'; }
        else label = t('go');
      }
      return h('section.zone.' + cls, {onpointerdown: e => tap(e, c)},
        h('h1.pixel', {id: 'zoneLabel'}, label, cls === 'count' ? h('span', {'data-count': '1'}) : null),
        sub ? h('p', null, sub) : null);
    },
  };

  RH.games.reflex = {host, phone};
})();
