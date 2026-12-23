"""Pin Drop: find a place on an offline map of the world.

The big screen names a place; everyone moves the map on their own phone and drops a pin. The closer
the pin, the more points. Coordinates stay on the computer until the reveal.
"""
from __future__ import annotations

import math

from .base import Game, places

ANSWER_TIME = 35.0
REVEAL = 10.0
MAX_POINTS = 1000
BULLSEYE = 100.0        # km: this close is a full score
FALLOFF = 2200.0        # km: how fast points fade with distance


def distance(a, b) -> float:
    """Kilometres between two (longitude, latitude) points."""
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    v = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(min(1.0, math.sqrt(v)))


def points_for(km: float) -> int:
    return round(MAX_POINTS * math.exp(-max(0.0, km - BULLSEYE) / FALLOFF))


def valid(pin) -> bool:
    return (isinstance(pin, list) and len(pin) == 2
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in pin)
            and -180 <= pin[0] <= 180 and -90 <= pin[1] <= 90)


class PinDrop(Game):
    id = 'pindrop'
    title = 'Pin Drop'
    content = 'pindrop'
    awards = (('navigator', 'closest', 'low'),)

    def begin(self):
        self.round = -1
        self.questions = self.room.deck(self.content).draw(self.rounds)
        self.next_round()

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= self.rounds:
            self.stopped = True
            self.room.finish(self.standings())
            return
        self.q = self.questions[self.round]
        self.pins = {}
        self.locked = set()
        self.rows = []
        self.step = 'answer'
        self.until(ANSWER_TIME)
        self.later(ANSWER_TIME, self.reveal)

    def reveal(self):
        self.new_step()
        self.step = 'reveal'
        km = {pid: distance(pin, self.q['at']) for pid, pin in self.pins.items()}
        order = sorted(km, key=km.get)
        place = places(order, km.get)
        for pid in order:
            self.note('closest', pid, round(km[pid]), 'min')
            self.score[pid] += points_for(km[pid])
        self.rows = [{'id': pid, 'place': place[pid], 'km': round(km[pid]), 'points': points_for(km[pid]),
                      'pin': self.pins[pid], 'total': self.score[pid]} for pid in order]
        self.rows += [{'id': pid, 'place': None, 'km': None, 'points': 0, 'pin': None, 'total': self.score[pid]}
                      for pid in self.players if pid not in km]
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def check_done(self):
        active = self.active()
        if self.step == 'answer' and active and all(pid in self.locked for pid in active):
            self.reveal()

    def input(self, pid, msg: dict):
        if pid not in self.players or self.step != 'answer' or pid in self.locked:
            return False
        if valid(msg.get('pin')):
            self.pins[pid] = msg['pin']      # counts even if the time runs out before "Lock in"
        if msg.get('lock') is True and pid in self.pins:
            self.locked.add(pid)
            self.check_done()
            return True
        return False

    def player_left(self, pid):
        self.check_done()

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        view = {'step': self.step, 'round': self.round + 1, 'rounds': self.rounds,
                'ends_in': self.ends_in(), 'name': self.q['name']}
        if self.step == 'reveal':
            view.update(at=self.q['at'], where=self.q['where'])
        return view

    def host_view(self) -> dict:
        view = self.common()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()},
                    answered=sorted(self.locked), rows=self.rows)
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        view['locked'] = pid in self.locked
        if self.step == 'reveal':
            view['mine'] = next(row for row in self.rows if row['id'] == pid)
        return view
