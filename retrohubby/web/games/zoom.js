// Zoom Out: a close-up of a phone photo slowly zooms out; guess what it is.
'use strict';
(() => {
  const {t, h} = RH;
  const START = 9;                       // how far in the close-up starts
  let lastKey = '', img = null, imgSrc = '', zoomStart = 0, zoomLen = 30, focus = [.5, .5];

  function scaleNow() {
    const k = Math.min(1, (performance.now() - zoomStart) / (zoomLen * 1000));
    return Math.pow(START, 1 - k);       // even feel: same ratio every second
  }
  const host = {
    onState(g, c) {
      const key = g.round + g.step;
      if (key !== lastKey) {
        if (g.step === 'reveal') c.fanfare(); else c.beep(440, .08);
        if (g.step === 'zoom') { zoomStart = performance.now() - (g.elapsed || 0) * 1000; zoomLen = g.zoom_time; }
      }
      lastKey = key;
    },
    tick() {
      if (img && lastKey.endsWith('zoom')) img.style.transform = 'scale(' + scaleNow() + ')';
    },
    view(g, c) {
      const who = c.player(g.photographer);
      if (g.step === 'shoot') {
        return h('div.ws', null, c.av(who, 96), h('h1.pixel.huge.pop', null, t('zo_shooting', {name: who.name})),
          h('p.rule', null, t('zo_shoot_host')), h('div.bar.wide', null, h('i', {'data-bar': '60'})));
      }
      if (g.image !== imgSrc || !img) { img = h('img.zoomimg', {src: g.image, alt: ''}); imgSrc = g.image; }
      focus = g.focus;
      img.style.transformOrigin = (focus[0] * 100) + '% ' + (focus[1] * 100) + '%';
      if (g.step === 'reveal') img.style.transform = 'scale(1)';
      const frame = h('div.zoomframe' + (g.step === 'reveal' ? '.done' : ''), null, img);
      if (g.step === 'zoom') {
        return h('div.zoom', null, frame, h('p.muted', null, t('zo_guess_host', {name: who.name})),
          h('p.dim', null, t('zo_found', {n: g.answered.length})));
      }
      return h('div.zoom', null, frame, h('h1.pixel.pop', null, g.label),
        h('div.votes', null, g.right.map(id => {
          const p = c.player(id);
          return h('div.vote.right', null, c.av(p, 32), h('span', null, p.name), h('b.pixel', null, '+' + g.gained[id]));
        }), g.gained[g.photographer] ? h('div.vote.right', null, c.av(who, 32), h('span', null, who.name + ' 📷'), h('b.pixel', null, '+' + g.gained[g.photographer])) : null));
    },
  };

  // Photo: shrink on the phone to about 640 px so it fits in one message.
  async function shrink(file) {
    const bitmap = await createImageBitmap(file);
    let size = 640;
    for (let q = .75; ; q -= .1) {
      const s = Math.min(1, size / Math.max(bitmap.width, bitmap.height));
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(bitmap.width * s); canvas.height = Math.round(bitmap.height * s);
      canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      const data = canvas.toDataURL('image/jpeg', q);
      if (data.length < 90000 || q < .3) return data.length < 90000 ? data : null;
      if (q < .5) size = 480;
    }
  }
  let photo = null, photoRound = -1, busy = false;
  const phone = {
    local: () => [photo ? photo.length : 0, busy],
    view(g, c) {
      if (g.step === 'shoot') {
        if (!g.is_photographer) return h('section.zone.locked', null, h('h1.pixel', null, t('zo_wait', {name: g.name})), h('p.muted', null, t('zo_wait_more')));
        if (photoRound !== g.round) { photo = null; photoRound = g.round; }
        const file = h('input', {type: 'file', accept: 'image/*', capture: 'environment', id: 'zoFile', hidden: true, onchange: async e => {
          const f = e.target.files[0]; if (!f) return;
          busy = true; c.render(true);
          try { photo = await shrink(f); } catch (err) { photo = null; }
          busy = false; c.render(true);
        }});
        const label = h('input.textin', {id: 'zoLabel', maxlength: 40, autocomplete: 'off', placeholder: t('zo_label'), 'aria-label': t('zo_label')});
        return h('section.ask', null, c.round(g), h('p.q', null, t('zo_your_turn')), h('p.dim.small', null, t('zo_tip')), file,
          photo ? h('img.sketchimg', {src: photo, alt: ''}) : null,
          h('button.btn.big' + (photo ? '.ghost' : '.primary'), {onclick: () => file.click(), disabled: busy}, busy ? '…' : t(photo ? 'zo_retake' : 'zo_take')),
          h('form.askform', {onsubmit: e => { e.preventDefault(); if (photo && label.value.trim()) c.send({t: 'input', image: photo, label: label.value.trim()}); }},
            label, h('button.btn.primary.big', {type: 'submit', disabled: !photo}, t('zo_send'))));
      }
      if (g.step === 'zoom') {
        if (g.is_photographer) return h('section.zone.locked', null, h('h1.pixel', null, g.label || ''), h('p.muted', null, t('zo_watch', {n: g.found})));
        if (g.got_it) return h('section.zone.locked', null, h('h1.pixel', null, t('zo_got')), h('p.big', null, g.last));
        const input = h('input.textin', {id: 'zoGuess', maxlength: 40, autocomplete: 'off', placeholder: t('sk_placeholder'), 'aria-label': t('sk_placeholder')});
        return h('section.ask', null, c.round(g), h('p.q', null, t('zo_what')),
          g.last ? h('p.err', null, t('zo_nope', {g: g.last})) : null,
          h('form.askform', {onsubmit: e => { e.preventDefault(); if (input.value.trim()) { c.send({t: 'input', text: input.value.trim()}); input.value = ''; } }},
            input, h('button.btn.primary.big', {type: 'submit'}, t('zo_guess'))));
      }
      return h('section.zone.reveal', null, h('h1.pixel.pop', null, g.label || ''),
        h('p.pixel.pts', null, t('your_points', {n: g.gained || 0})), h('p.muted', null, t('your_total', {n: g.total || 0})));
    },
  };
  RH.games.zoom = {host, phone};
})();
