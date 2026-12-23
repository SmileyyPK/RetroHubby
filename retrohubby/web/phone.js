// Phone controller: join with a nickname and a doodle, then only private things —
// the tap zone, your own result and place. All timing is measured here, on the phone.
'use strict';
(() => {
  const {t, h, $, num} = RH;
  const COLORS = ['#f5f5f6', '#ff2a3d', '#ffb020', '#22c55e', '#38bdf8', '#a78bfa'];
  const store = {
    get: k => { try { return localStorage.getItem('rh:' + k); } catch (e) { return null; } },
    set: (k, v) => { try { if (v == null) localStorage.removeItem('rh:' + k); else localStorage.setItem('rh:' + k, v); } catch (e) { /* private mode */ } },
  };
  const query = new URLSearchParams(location.search);
  let room = (query.get('room') || store.get('room') || '').toUpperCase();
  let S = null, me = null, sock = null, pending = null, error = '', bye = '';
  let canvas = null, drawn = false, editing = false;

  const tokenKey = () => 'token:' + room;

  // --- join form ------------------------------------------------------------
  function avatarPad() {
    canvas = h('canvas.pad', {width: 160, height: 160});
    const ctx = canvas.getContext('2d');
    let color = COLORS[0], last = null;
    const reset = () => { ctx.fillStyle = '#151518'; ctx.fillRect(0, 0, 160, 160); drawn = false; };
    reset();
    const saved = store.get('avatar');
    if (saved) { const img = new Image(); img.onload = () => { ctx.drawImage(img, 0, 0, 160, 160); drawn = true; }; img.src = saved; }
    const at = e => { const r = canvas.getBoundingClientRect(); return [(e.clientX - r.left) * 160 / r.width, (e.clientY - r.top) * 160 / r.height]; };
    canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); last = at(e); line(last, last); });
    canvas.addEventListener('pointermove', e => { if (last) { const p = at(e); line(last, p); last = p; } });
    ['pointerup', 'pointercancel'].forEach(n => canvas.addEventListener(n, () => { last = null; }));
    function line(a, b) {
      ctx.strokeStyle = color; ctx.lineWidth = 9; ctx.lineCap = ctx.lineJoin = 'round';
      ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0] + .01, b[1]); ctx.stroke();
      drawn = true;
    }
    const swatches = COLORS.map(c => h('button.swatch' + (c === color ? '.on' : ''), {style: {background: c}, 'aria-label': c, onclick: e => {
      color = c; swatches.forEach(s => s.classList.remove('on')); e.currentTarget.classList.add('on'); }}));
    return h('div.draw', null, canvas, h('div.tools', null, swatches,
      h('button.btn.small.ghost', {onclick: () => { reset(); store.set('avatar', null); }}, t('clear'))));
  }

  // PNG of the doodle, scaled down if a busy drawing would be too big to send.
  function shrink(src) {
    let data = src.toDataURL('image/png');
    if (data.length > 70000) {
      const small = h('canvas', {width: 96, height: 96});
      small.getContext('2d').drawImage(src, 0, 0, 96, 96);
      data = small.toDataURL('image/png');
    }
    return data;
  }

  function joinView() {
    const code = h('input.codein.pixel', {value: room, maxlength: 4, autocapitalize: 'characters', autocomplete: 'off', spellcheck: 'false', inputmode: 'text', 'aria-label': t('room_code')});
    const name = h('input.namein', {value: store.get('name') || '', maxlength: 16, autocomplete: 'nickname', placeholder: t('nickname'), 'aria-label': t('nickname')});
    const go = h('button.btn.primary.big', {type: 'submit'}, pending ? t('joining') : t('join'));
    const form = h('form.joinform', {onsubmit: e => {
      e.preventDefault();
      room = code.value.trim().toUpperCase();
      store.set('room', room); store.set('name', name.value.trim());
      const avatar = drawn ? shrink(canvas) : null;
      store.set('avatar', avatar);
      pending = {t: 'join', room, name: name.value.trim(), avatar};
      error = '';
      sock.send({t: 'join', room: pending.room, name: pending.name});
      render();
    }},
    h('label', null, h('span.muted', null, t('room_code')), code),
    h('label', null, h('span.muted', null, t('nickname')), name),
    h('span.muted', null, t('draw_avatar')),
    avatarPad(),
    error ? h('p.err', null, t('err_' + error)) : null,
    go);
    return h('section.join', null, h('header.logo', null, h('img', {src: 'icon.svg', alt: ''}), h('span.pixel', null, 'Retro', h('b', null, 'Hubby'))), form);
  }

  // --- in the room ----------------------------------------------------------
  function meCard() {
    return h('div.me', null, RH.avatar(S.me, store.get('avatar'), 56), h('div', null, h('b', null, S.me.name), h('span.muted.pixel', null, String(S.me.evening))));
  }

  // Change the nickname or the doodle without leaving the room (lobby only).
  function profileView() {
    const name = h('input.namein', {id: 'nameEdit', value: S.me.name, maxlength: 16, autocomplete: 'nickname', 'aria-label': t('nickname')});
    const form = h('form.joinform', {onsubmit: e => {
      e.preventDefault();
      const value = name.value.trim();
      if (value && value !== S.me.name) { sock.send({t: 'rename', name: value}); store.set('name', value); }
      const avatar = drawn ? shrink(canvas) : null;
      if (avatar !== store.get('avatar')) { store.set('avatar', avatar); sock.send({t: 'avatar', data: avatar}); }
      editing = false; error = '';
      render(true);
    }},
    h('label', null, h('span.muted', null, t('nickname')), name),
    h('span.muted', null, t('draw_avatar')),
    avatarPad(),
    error ? h('p.err', null, t('err_' + error)) : null,
    h('button.btn.primary.big', {type: 'submit'}, t('save')),
    h('button.btn.ghost.small.leave', {type: 'button', onclick: () => { editing = false; error = ''; render(true); }}, t('cancel')));
    return h('section.join.profile', null, form);
  }

  function lobbyView() {
    const ready = S.me.ready;
    return h('section.lobby', null, meCard(),
      ready ? null : h('button.btn.ghost.small.edit', {onclick: () => { editing = true; error = ''; render(true); }}, t('edit_profile')),
      h('div.grow', null,
        h('button.readybtn' + (ready ? '.on' : ''), {onclick: () => sock.send({t: 'ready', value: !ready})},
          h('span.pixel', null, ready ? t('ready') + '!' : t('im_ready'))),
        h('p.muted.center' + (ready ? '.pulse' : ''), null, ready ? t('waiting_host') : ''),
        ready ? h('button.btn.ghost.small', {onclick: () => sock.send({t: 'ready', value: false})}, t('cancel_ready')) : null),
      h('p.dim.small.center', null, t('keep_open')),
      h('button.btn.ghost.small.leave', {onclick: leave}, t('leave')));
  }

  // A marathon latecomer may ask to join from the next game.
  function joinNext() {
    const m = S.marathon;
    if (!m || m.in) return null;
    return S.me.ready
      ? [h('p.ok.center', null, t('joined_next')),
        h('button.btn.ghost.small', {onclick: () => sock.send({t: 'ready', value: false})}, t('cancel_join'))]
      : [h('p.muted.center', null, t('marathon_late')),
        h('button.btn.primary.big', {onclick: () => sock.send({t: 'ready', value: true})}, t('join_next'))];
  }

  // Not in this game (joined late): what is on the big screen, and the rules to learn meanwhile.
  function waitingView() {
    const w = S.watch || {};
    return h('section.lobby.watch', null, meCard(), h('div.grow', null,
      h('span.muted', null, t('now_playing')),
      w.title ? h('h1.pixel.red.center', null, w.title) : null,
      w.round ? h('span.muted.mono', null, t('round', {n: w.round, m: w.rounds})) : null,
      S.game_id ? h('p.center.howto', null, t('desc_' + S.game_id)) : null,
      joinNext() || h('p.muted.center.pulse', null, t('in_progress'))));
  }

  // What a game module may use on the phone.
  const ctx = {
    get S() { return S; },
    send: msg => sock.send(msg),
    render: force => render(force),
    buzz,
    round: g => h('span.muted', null, t('round', {n: g.round, m: g.rounds})),
    // The usual end-of-round card: place, what you did, points and total.
    revealCard(place, value, points, total, extra) {
      return h('section.zone.reveal', null,
        h('h1.pixel.pop', null, place ? '#' + place : '–'),
        value ? h('p.big', null, value) : null,
        extra || null,
        h('p.pixel.pts', null, t('your_points', {n: points || 0})),
        h('p.muted', null, t('your_total', {n: total || 0})));
    },
  };
  const module = () => S && RH.games[S.game_id];

  function gameView() {
    const m = module();
    return m ? m.phone.view(S.game, ctx) : waitingView();
  }

  function resultsView() {
    const f = S.final;
    return h('section.lobby', null, meCard(),
      h('div.grow', null,
        f ? h('h1.pixel.place', null, '#' + f.place) : null,
        f ? h('p.big', null, t('you_placed', {n: f.place})) : null,
        f ? h('p.muted', null, t('your_total', {n: f.score})) : null,
        (S.awards || []).map(a => h('div.myaward.pop', null, h('span.muted.small', null, t('your_award')),
          h('b.pixel', null, t('aw_' + a.key)), h('span.dim.mono', null, t('aw_' + a.key + '_v', {v: RH.num(a.value)})))),
        S.me.ready ? h('p.muted.pulse', null, t('waiting_host'))
          : h('button.btn.primary.big', {onclick: () => sock.send({t: 'ready', value: true})}, t('play_again'))),
      h('button.btn.ghost.small.leave', {onclick: leave}, t('leave')));
  }

  function betweenView() {
    const m = S.marathon || {};
    return h('section.lobby', null, meCard(), h('div.grow', null,
      h('span.muted', null, t('marathon_game', {n: m.index, m: m.count})),
      h('h1.pixel.red.center', null, m.title || ''),
      m.next ? h('p.center.howto', null, t('desc_' + m.next)) : null,
      joinNext() || h('p.muted.center', null, t('phone_next'))));
  }

  function byeView() {
    return h('section.lobby', null, h('div.grow', null, h('h1.pixel.red', null, 'Bye'), h('p.muted.center', null, t('bye_' + bye)),
      h('button.btn.primary.big', {onclick: () => { bye = ''; sock.restart(); render(); }}, t('rejoin'))));
  }

  function buzz(ms) { if (navigator.vibrate) navigator.vibrate(ms); }

  // --- wiring ---------------------------------------------------------------
  let countEnd = 0;
  setInterval(() => {
    document.querySelectorAll('[data-count]').forEach(el => { el.textContent = Math.max(1, Math.ceil((countEnd - performance.now()) / 1000)); });
  }, 100);

  // Rebuild only when something this phone shows has changed: a tap must never land
  // on an element that is being replaced because another player's progress arrived.
  let shown = '';
  function render(force) {
    const g = S && S.game ? Object.assign({}, S.game, {ends_in: 0}) : null;
    const m = module();
    const local = m && m.phone.local ? m.phone.local() : null;
    const sig = JSON.stringify([bye, !!me, error, editing, pending && 1, S && [S.lang, S.phase, S.playing, S.me, S.final, S.awards, S.game_id, S.marathon && [S.marathon.next, S.marathon.in], S.watch], g, local]);
    if (!force && sig === shown && document.getElementById('app').firstChild) return;
    shown = sig;
    // Keep what the player is typing when the view is rebuilt.
    const active = document.activeElement, keep = active && active.id && active.tagName === 'INPUT'
      ? {id: active.id, value: active.value, start: active.selectionStart, end: active.selectionEnd} : null;
    RH.setLang(S ? S.lang : RH.lang);
    let view;
    if (bye) view = byeView();
    else if (!me || !S) view = joinView();
    else if (S.phase === 'game') view = S.playing && S.game ? gameView() : waitingView();
    else if (S.phase === 'results') view = resultsView();
    else if (S.phase === 'between') view = betweenView();
    else if (editing) view = profileView();
    else view = lobbyView();
    document.body.dataset.view = view.className;
    $('#app').replaceChildren(view);
    const again = keep && document.getElementById(keep.id);
    if (again) {
      again.value = keep.value;
      again.focus();
      try { again.setSelectionRange(keep.start, keep.end); } catch (e) { /* number inputs */ }
    }
  }

  function leave() {
    sock.send({t: 'leave'});
    store.set(tokenKey(), null);
    me = null; S = null;
    render();
  }

  function onMessage(msg) {
    if (msg.t === 'frame') {      // light messages between two states: nothing to rebuild
      const m = module();
      if (m && m.phone.frame) m.phone.frame(msg);
      return;
    }
    if (msg.t === 'welcome') {
      me = msg; room = msg.room;
      store.set('room', room); store.set(tokenKey(), msg.token);
      if (pending && pending.avatar) sock.send({t: 'avatar', data: pending.avatar});
      pending = null; error = '';
    } else if (msg.t === 'state') {
      S = msg;
      document.body.classList.toggle('still', S.motion === false);
      if (S.phase !== 'lobby') editing = false;
      if (S.game) {
        countEnd = performance.now() + S.game.ends_in * 1000;
        const m = module();
        if (m && m.phone.onState && S.playing) m.phone.onState(S.game, ctx);
      }
    } else if (msg.t === 'error' && msg.soft) {
      error = msg.code; editing = true;   // e.g. the new nickname is taken: stay in the room
    } else if (msg.t === 'error') {
      if (store.get(tokenKey()) && !pending) store.set(tokenKey(), null);   // stale token: ask again
      else error = msg.code;
      pending = null; me = null; S = null;
    } else if (msg.t === 'bye') {
      bye = msg.reason; me = null; S = null;
      if (msg.reason !== 'replaced') store.set(tokenKey(), null);
      sock.stop();
    }
    render();
  }

  function onOpen() {
    const token = room && store.get(tokenKey());
    if (token) sock.send({t: 'join', room, token});
    else if (pending) sock.send({t: 'join', room: pending.room, name: pending.name});
  }

  RH.loadTexts().then(async () => {
    try { RH.setLang((await (await fetch('info', {cache: 'no-store'})).json()).lang); } catch (e) { RH.setLang('en'); }
    render();
    sock = RH.socket(onOpen, onMessage, up => { $('#lost').hidden = up || !!bye; });
  });
})();
