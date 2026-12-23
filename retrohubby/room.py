"""One party room: players, the host screen and the running game.

Every message from a socket goes through Room.handle() under one lock; after each
change the room pushes a fresh state to the host screen and to every phone.
A connection is any object with send(text) -> bool and close().
"""
from __future__ import annotations

import hmac
import json
import random
import secrets
import threading
import webbrowser
from pathlib import Path

from . import APP_NAME, REPO, __version__, i18n, selfupdate, updates
from .clock import Scheduler
from .content import Seen
from .games import GAMES

CODE_LETTERS = 'BCDFGHJKLMNPQRSTVWXZ'   # no vowels: no accidental words, no O/0 or I/1
COLORS = ('#ff2a3d', '#ffb020', '#22c55e', '#38bdf8', '#a78bfa', '#f472b6', '#facc15', '#2dd4bf',
          '#fb923c', '#84cc16', '#e879f9', '#60a5fa', '#f5f5f6', '#c084fc', '#fda4af', '#14b8a6')
MARATHON = 'marathon'  # every game in a row, one score, results at the end
BETWEEN = 8.0          # seconds of "next game" screen in a marathon
MIN_PLAYERS = 2
NAME_MAX = 16
AVATAR_PREFIX = 'data:image/png;base64,'
AVATAR_MAX = 80_000
HOST_GONE = 90.0       # quit when the host screen has been closed this long


def new_code(rng=secrets) -> str:
    return ''.join(rng.choice(CODE_LETTERS) for _ in range(4))


def clean_name(value) -> str:
    if not isinstance(value, str):
        return ''
    name = ' '.join(''.join(ch if ch.isprintable() else ' ' for ch in value).split())
    return name[:NAME_MAX]


class Player:
    def __init__(self, pid: int, name: str, color: str):
        self.id = pid
        self.token = secrets.token_urlsafe(16)
        self.name = name
        self.color = color
        self.avatar = None
        self.ready = False
        self.score = 0       # this game
        self.evening = 0     # every game since the app started
        self.conn = None

    @property
    def connected(self) -> bool:
        return self.conn is not None

    def public(self) -> dict:
        return {'id': self.id, 'name': self.name, 'color': self.color, 'ready': self.ready,
                'score': self.score, 'evening': self.evening, 'connected': self.connected,
                'avatar': self.avatar is not None}


class Room:
    def __init__(self, settings, clock=None, rng: random.Random | None = None, code: str | None = None):
        self.lock = threading.RLock()
        self.settings = settings
        self.clock = clock or Scheduler()
        self.rng = rng or random.Random()
        self.code = code or new_code()
        self.host_token = secrets.token_urlsafe(18)
        self.players: dict[int, Player] = {}
        self.hosts = set()
        self.conns = {}            # phone connection -> player id
        self.next_id = 1
        self.phase = 'lobby'       # lobby | game | between | results
        self.marathon = None       # {'queue': [game ids], 'index': i, 'roster': [ids], 'totals': {id: points}}
        self.between_until = 0.0
        self.cancel_between = None
        self.game = None
        self.final = []
        self.awards = []           # titles earned in this game (or this whole marathon)
        self.decks = {}            # game content drawn without repeats for the whole evening
        self.seen = Seen(Path(settings.path).parent / 'seen.json' if getattr(settings, 'path', None) else None)
        self.url = ''              # address phones open; set by the server
        self.addresses = []
        self.notice = ''           # e.g. 'no_network'
        self.closed = threading.Event()
        self.host_left = None
        self.cancel_quit = None
        self.release = None        # a newer version on GitHub
        self.update_info = {'version': None, 'status': ''}
        self.checker = updates.check_in_background     # replaced in tests
        self.installer = selfupdate.update_or_open
        i18n.set_language(settings['lang'])
        selfupdate.language = i18n.language

    # --- entry points used by the server -------------------------------------
    def handle(self, conn, text: str, loopback: bool = False):
        try:
            msg = json.loads(text)
        except ValueError:
            return
        if not isinstance(msg, dict) or not isinstance(msg.get('t'), str):
            return
        with self.lock:
            kind = msg['t']
            if kind == 'host':
                self.host_hello(conn, msg, loopback)
            elif conn in self.hosts:
                self.host_command(conn, kind, msg)
            elif kind == 'join':
                self.join(conn, msg)
            elif conn in self.conns:
                if self.player_command(self.conns[conn], kind, msg) is False:
                    return
            else:
                return
            self.push()

    def disconnect(self, conn):
        with self.lock:
            if conn in self.hosts:
                self.hosts.discard(conn)
                if not self.hosts:
                    self.host_left = self.clock.now()
                    self.cancel_quit = self.clock.later(HOST_GONE, self.quit_if_alone)
            pid = self.conns.pop(conn, None)
            if pid is not None and pid in self.players and self.players[pid].conn is conn:
                self.players[pid].conn = None
                if self.game and self.phase == 'game':
                    self.game.player_left(pid)
            self.push()

    def quit_if_alone(self):
        with self.lock:
            if not self.hosts:
                self.close()

    def close(self):
        with self.lock:
            if self.game:
                self.game.stop()
            for conn in list(self.hosts) + list(self.conns):
                conn.close()
            self.closed.set()

    # --- host screen -----------------------------------------------------------
    def host_hello(self, conn, msg, loopback):
        token = msg.get('token')
        if not loopback or not isinstance(token, str) or not hmac.compare_digest(token, self.host_token):
            conn.send(json.dumps({'t': 'error', 'code': 'auth'}))
            conn.close()
            return
        self.hosts.add(conn)
        if self.cancel_quit:
            self.cancel_quit()
            self.cancel_quit = None
        for p in self.players.values():
            if p.avatar:
                conn.send(json.dumps({'t': 'avatar', 'id': p.id, 'data': p.avatar}))

    def host_command(self, conn, kind, msg):
        if kind == 'start':
            self.start(msg.get('game', 'reflex'), msg.get('games'))
        elif kind == 'settings' and isinstance(msg.get('values'), dict):
            self.settings.update(msg['values'])
            i18n.set_language(self.settings['lang'])
        elif kind == 'check_updates':
            self.check_updates(manual=True)
        elif kind == 'update':
            self.install_update()
        elif kind == 'kick':
            self.remove(msg.get('id'), 'kicked')
        elif kind == 'lobby':
            self.to_lobby()
        elif kind == 'quit':
            self.close()

    # --- updates ---------------------------------------------------------------
    def check_updates(self, manual: bool = True, delay: float = 0.0):
        """Ask GitHub for a newer release; the host screen shows it in the top bar."""
        if manual:
            self.update_info['status'] = i18n.t('update.checking')

        def done(release, error):
            with self.lock:
                if release is not None:
                    self.release = release
                    self.update_info = {'version': release.version, 'status': ''}
                elif manual:
                    self.update_info['status'] = error or i18n.t('update.latest', version=__version__)
                self.push()
        self.checker(REPO, APP_NAME, __version__, done, delay=delay)

    def install_update(self):
        """Download, swap and restart (packaged app); otherwise open the download in the browser."""
        if self.release is None:
            return

        def status(text):
            with self.lock:
                self.update_info['status'] = text
                self.push()
        self.installer(self.release, webbrowser.open, status, self.close, status)

    @property
    def max_players(self) -> int:
        return self.settings['max_players']

    def start(self, game_id, games=None):
        """games: for a marathon, the chosen games in the order to play them (default: every game)."""
        if self.phase in ('game', 'between'):
            return
        ids = [p.id for p in self.players.values() if p.ready and p.connected]
        if game_id == MARATHON:
            chosen = [g for g in dict.fromkeys(x for x in games if isinstance(x, str)) if g in GAMES] \
                if isinstance(games, list) else []
            queue = [g for g in (chosen or list(GAMES))
                     if len(ids) >= max(MIN_PLAYERS, GAMES[g].min_players)]
            if len(ids) < MIN_PLAYERS or not queue:
                return
            self.marathon = {'queue': queue, 'index': 0, 'roster': ids, 'totals': {pid: 0 for pid in ids}}
        elif game_id not in GAMES or len(ids) < max(MIN_PLAYERS, GAMES[game_id].min_players):
            return
        else:
            self.marathon = None
        for p in self.players.values():
            p.score = 0
        self.final = []
        self.awards = []
        self.launch(self.marathon['queue'][0] if self.marathon else game_id, ids)

    def launch(self, game_id, ids):
        self.phase = 'game'
        self.game = GAMES[game_id](self, ids, self.settings['rounds'], self.rng)
        self.game.begin()

    def marathon_ids(self) -> list:
        return [pid for pid in self.marathon['roster'] if pid in self.players and self.players[pid].connected]

    def next_in_marathon(self):
        """After the "next game" screen: the next game that still has enough players, or the results."""
        with self.lock:
            self.cancel_between = None
            if self.phase != 'between' or not self.marathon:
                return
            m = self.marathon
            for p in self.players.values():   # latecomers who asked to join start from zero
                if p.ready and p.connected and p.id not in m['roster']:
                    m['roster'].append(p.id)
                    m['totals'][p.id] = 0
            ids = self.marathon_ids()
            while m['index'] < len(m['queue']) and len(ids) < max(MIN_PLAYERS, GAMES[m['queue'][m['index']]].min_players):
                m['index'] += 1   # someone left: skip a game that now has too few players
            if m['index'] >= len(m['queue']):
                self.finish_marathon()
            else:
                self.launch(m['queue'][m['index']], ids)
            self.push()

    def finish_marathon(self):
        totals = self.marathon['totals']
        order = sorted(totals, key=lambda pid: -totals[pid])
        place = {}
        for i, pid in enumerate(order):
            place[pid] = place[order[i - 1]] if i and totals[pid] == totals[order[i - 1]] else i + 1
        self.game = None
        self.end_game([{'id': pid, 'score': totals[pid], 'place': place[pid]} for pid in order if pid in self.players])

    def deck(self, name: str):
        from .content import Deck, load
        if name not in self.decks:
            self.decks[name] = Deck(load(name), self.rng, self.seen, name)
        return self.decks[name]

    def finish(self, standings: list):
        """Called by the game when its last round is over."""
        if self.game:
            won = self.game.winners()
            # A marathon keeps one title per game, so the results screen stays readable.
            self.awards.extend(won[:1] if self.marathon else won)
        if self.marathon:
            m = self.marathon
            for row in standings:
                if row['id'] in m['totals']:
                    m['totals'][row['id']] += row['score']
            m['index'] += 1
            if m['index'] < len(m['queue']):
                self.phase = 'between'
                self.between_until = self.clock.now() + BETWEEN
                self.cancel_between = self.clock.later(BETWEEN, self.next_in_marathon)
                return
            self.finish_marathon()
            return
        self.end_game(standings)

    def end_game(self, standings: list):
        self.phase = 'results'
        for row in standings:
            p = self.players.get(row['id'])
            if p:
                p.score = row['score']
                p.evening += row['score']
                row['evening'] = p.evening
        self.final = standings
        for p in self.players.values():
            p.ready = False

    def to_lobby(self):
        if self.game:
            self.game.stop()
        if self.cancel_between:
            self.cancel_between()
            self.cancel_between = None
        self.marathon = None
        self.game = None
        self.phase = 'lobby'
        self.final = []
        self.awards = []

    def remove(self, pid, reason):
        p = self.players.pop(pid, None) if isinstance(pid, int) else None
        if not p:
            return
        if p.conn:
            p.conn.send(json.dumps({'t': 'bye', 'reason': reason}))
            self.conns.pop(p.conn, None)
            p.conn.close()
        if self.game and self.phase == 'game' and pid in self.game.players:
            self.game.player_left(pid)
        for conn in self.hosts:
            conn.send(json.dumps({'t': 'avatar', 'id': pid, 'data': None}))

    # --- phones -----------------------------------------------------------------
    def join(self, conn, msg):
        if str(msg.get('room', '')).strip().upper() != self.code:
            conn.send(json.dumps({'t': 'error', 'code': 'room'}))
            return
        token = msg.get('token')
        player = next((p for p in self.players.values()
                       if isinstance(token, str) and hmac.compare_digest(p.token, token)), None)
        if player is None:
            name = clean_name(msg.get('name'))
            if not name:
                conn.send(json.dumps({'t': 'error', 'code': 'name'}))
                return
            same = next((p for p in self.players.values() if p.name.casefold() == name.casefold()), None)
            if same and same.connected:
                conn.send(json.dumps({'t': 'error', 'code': 'name_taken'}))
                return
            if same:
                # A phone that lost its token (new browser, private mode, cleared data) comes back
                # under the same name: it takes over the offline player, points and all.
                player = same
            elif len(self.players) >= self.max_players:
                conn.send(json.dumps({'t': 'error', 'code': 'full'}))
                return
            else:
                used = {p.color for p in self.players.values()}
                color = next((c for c in COLORS if c not in used), COLORS[0])
                player = Player(self.next_id, name, color)
                self.next_id += 1
                self.players[player.id] = player
        elif player.conn and player.conn is not conn:
            # The same phone came back on a new socket (sleep, refresh): drop the old one.
            old = player.conn
            self.conns.pop(old, None)
            old.send(json.dumps({'t': 'bye', 'reason': 'replaced'}))
            old.close()
        player.conn = conn
        self.conns[conn] = player.id
        conn.send(json.dumps({'t': 'welcome', 'id': player.id, 'token': player.token,
                              'room': self.code, 'name': player.name}))

    def player_command(self, pid, kind, msg):
        p = self.players.get(pid)
        if not p:
            return
        if kind == 'ready' and self.phase not in ('game', 'between'):
            p.ready = bool(msg.get('value'))
            if self.phase == 'results' and p.ready and all(
                    q.ready for q in self.players.values() if q.connected):
                self.to_lobby()   # everyone pressed "Play again"
        elif kind == 'ready' and self.marathon and pid not in self.marathon['roster']:
            p.ready = bool(msg.get('value'))   # a latecomer joins the marathon from its next game
        elif kind == 'avatar':
            data = msg.get('data')
            if data is None or (isinstance(data, str) and data.startswith(AVATAR_PREFIX) and len(data) <= AVATAR_MAX):
                p.avatar = data   # None: back to the letter
                for conn in self.hosts:
                    conn.send(json.dumps({'t': 'avatar', 'id': pid, 'data': data}))
        elif kind == 'rename' and self.phase in ('lobby', 'results'):
            name = clean_name(msg.get('name'))
            if not name:
                p.conn.send(json.dumps({'t': 'error', 'code': 'name', 'soft': True}))
            elif any(q is not p and q.name.casefold() == name.casefold() for q in self.players.values()):
                p.conn.send(json.dumps({'t': 'error', 'code': 'name_taken', 'soft': True}))
            else:
                p.name = name
        elif kind == 'input' and self.phase == 'game' and self.game:
            return self.game.input(pid, msg)
        elif kind == 'leave':
            self.remove(pid, 'left')

    # --- state ------------------------------------------------------------------
    def host_state(self) -> dict:
        return {'t': 'state', 'role': 'host', 'room': self.code, 'url': self.url, 'version': __version__,
                'addresses': self.addresses, 'notice': self.notice,
                'lang': self.settings['lang'], 'settings': dict(self.settings.data),
                'phase': self.phase, 'min': MIN_PLAYERS, 'max': self.max_players,
                'game_id': self.game.id if self.game else None,
                'marathon': self.marathon_view(),
                'games': [{'id': g.id, 'title': g.title, 'min': max(MIN_PLAYERS, g.min_players)}
                          for g in GAMES.values()],
                'players': [p.public() for p in self.players.values()],
                'game': self.game.host_view() if self.game and self.phase == 'game' else None,
                'update': self.update_info,
                'final': self.final, 'awards': self.awards if self.phase == 'results' else []}

    def marathon_view(self):
        m = self.marathon
        if not m:
            return None
        view = {'index': min(m['index'], len(m['queue']) - 1) + 1, 'count': len(m['queue']), 'queue': m['queue'],
                'next': m['queue'][m['index']] if m['index'] < len(m['queue']) else None}
        view['title'] = GAMES[view['next']].title if view['next'] else ''
        if self.phase == 'between':
            view['ends_in'] = max(0.0, round(self.between_until - self.clock.now(), 2))
        return view

    def phone_state(self, p: Player, progress: dict | None = None) -> dict:
        playing = bool(self.game and self.phase == 'game' and p.id in self.game.players)
        mine = next((row for row in self.final if row['id'] == p.id), None)
        state = {'t': 'state', 'role': 'phone', 'room': self.code, 'lang': self.settings['lang'],
                 'motion': self.settings['motion'],
                 'phase': self.phase, 'me': p.public(), 'playing': playing,
                 'game_id': self.game.id if self.game else None,
                 'game': self.game.phone_view(p.id) if playing else None,
                 'final': mine, 'players': len(self.final), 'marathon': self.marathon_view(),
                 'awards': [a for a in self.awards if p.id in a['ids']] if self.phase == 'results' else []}
        if not playing and self.game and self.phase == 'game':
            # A latecomer watches: which game, which round, its rules.
            state['watch'] = dict(progress or {}, title=self.game.title)
        if self.marathon:
            state['marathon']['in'] = p.id in self.marathon['roster']
        return state

    def send_hosts(self, msg: dict):
        """A light message for the big screen only, e.g. a moving brush between two full states."""
        text = json.dumps(msg)
        with self.lock:
            for conn in list(self.hosts):
                if not conn.send(text):
                    self.hosts.discard(conn)

    def send_phone(self, pid, msg: dict):
        """A light message for one phone, e.g. how well a tap was timed."""
        with self.lock:
            p = self.players.get(pid)
            if p and p.conn:
                p.conn.send(json.dumps(msg))

    def push(self):
        with self.lock:
            state = self.host_state()
            host = json.dumps(state)
            for conn in list(self.hosts):
                if not conn.send(host):
                    self.hosts.discard(conn)
            game = state['game'] or {}
            progress = {'round': game.get('round'), 'rounds': game.get('rounds')}
            for p in list(self.players.values()):
                if p.conn:
                    p.conn.send(json.dumps(self.phone_state(p, progress)))
