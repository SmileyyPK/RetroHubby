// Junk Auction: live bidding on items only the appraiser can value.
'use strict';
(() => {
  const {t, h, pick} = RH;
  let lastKey = '', lastBid = 0;
  const host = {
    onState(g, c) {
      const key = g.round + g.step;
      if (key !== lastKey) { if (g.step === 'reveal') c.fanfare(); else if (g.step === 'bid') c.beep(660, .1); }
      if (g.step === 'bid' && g.bids > lastBid) c.beep(880, .05);
      lastKey = key; lastBid = g.step === 'bid' ? g.bids : 0;
    },
    view(g, c) {
      const leader = g.leader != null ? c.player(g.leader) : null;
      const item = h('div.lot.panel', null, h('span.muted.pixel.small', null, t('ja_lot', {n: g.round})),
        h('h1.lotname', null, pick(g.item)),
        h('p.muted', null, t('ja_range', {a: g.low, b: g.high})),
        h('p.dim.small', null, t('ja_appraiser', {name: c.player(g.appraiser).name})));
      if (g.step === 'intro') return h('div.auction', null, item, h('p.rule', null, t('ja_intro')));
      if (g.step === 'bid') {
        return h('div.auction', null, item,
          h('div.bidnow', null, h('span.muted', null, t('ja_bid')), h('b.pixel', null, String(g.bid)),
            leader ? h('div.by', null, c.av(leader, 40), h('span', null, leader.name)) : h('span.dim', null, t('ja_nobody'))),
          h('p.pixel.timer', null, c.countdown()));
      }
      const profit = leader ? g.value - g.bid : 0;
      return h('div.auction', null, item,
        h('div.bidnow.pop', null, h('span.muted', null, t('ja_value')), h('b.pixel', null, String(g.value)),
          leader ? h('p.big', null, t('ja_sold', {name: leader.name, n: g.bid})) : h('p.big', null, t('ja_unsold')),
          leader ? h('p.pixel' + (profit >= 0 ? '.ok' : '.red'), null, (profit >= 0 ? '+' : '') + profit) : null,
          g.fee ? h('p.muted', null, t('ja_fee', {name: c.player(g.appraiser).name, n: g.fee})) : null),
        h('p.dim', null, c.withCount('next_in')));
    },
  };
  const phone = {
    view(g, c) {
      const head = h('div.wallet', null, c.round(g), h('span.pixel', null, t('ja_coins', {n: g.coins})));
      const info = h('div.lotphone', null, h('p.q', null, pick(g.item)),
        g.is_appraiser ? h('p.secret', null, t('ja_secret', {n: g.secret})) : h('p.muted', null, t('ja_range', {a: g.low, b: g.high})));
      if (g.step === 'intro') {
        return h('section.ask', null, head, info, h('p.muted', null, g.is_appraiser ? t('ja_you_appraise') : t('ja_get_ready')));
      }
      if (g.step === 'bid') {
        const leading = g.leader === c.S.me.id;
        return h('section.ask.auctionphone', null, head, info,
          h('div.bidnow', null, h('span.muted', null, t('ja_bid')), h('b.pixel', null, String(g.bid)),
            h('span' + (leading ? '.ok' : '.dim'), null, leading ? t('ja_leading') : '')),
          h('div.raises', null, g.raises.map(r => h('button.btn.primary.big', {
            disabled: leading || g.bid + r > g.coins, onclick: () => { c.send({t: 'input', raise: r}); c.buzz(20); }}, '+' + r))),
          h('p.dim.small.center', null, t('ja_how')));
      }
      const mine = g.leader === c.S.me.id;
      return h('section.zone.reveal', null, h('h1.pixel.pop', null, mine ? t('ja_yours') : t('ja_value_short', {n: g.value})),
        mine ? h('p.big', null, t('ja_paid', {n: g.bid, v: g.value})) : null,
        h('p.muted', null, t('your_total', {n: g.total})));
    },
  };
  RH.games.auction = {host, phone};
})();
