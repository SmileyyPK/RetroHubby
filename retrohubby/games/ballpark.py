"""Ballpark: number questions nobody knows exactly.

answer  everyone types a number on the phone
bet     all guesses go up on the big screen; pick the one you think is closest
reveal  the real answer: points by how close you were, +BET_POINTS for a good bet
"""
from __future__ import annotations

import math

from .base import Game, place_points, places

ANSWER_TIME = 35.0
BET_TIME = 15.0
REVEAL = 9.0
BET_POINTS = 300
LIMIT = 1e12


def number(value):
    """A finite number from the phone, or None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or abs(value) > LIMIT:
        return None
    return int(value) if float(value).is_integer() else round(float(value), 3)


class Ballpark(Game):
    id = 'ballpark'
    title = 'Ballpark'
    content = 'ballpark'
    awards = (('bullseye', 'closest', 'high'),)

    def begin(self):
        self.questions = self.room.deck(self.content).draw(self.rounds)
        self.round = -1
        self.next_round()

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= len(self.questions):
            self.stopped = True
            self.room.finish(self.standings())
            return
        self.q = self.questions[self.round]
        self.step = 'answer'
        self.guesses, self.bets, self.options = {}, {}, []
        self.points, self.places, self.bonus = {}, {}, {}
        self.until(ANSWER_TIME)
        self.later(ANSWER_TIME, self.to_bet)

    def to_bet(self):
        self.new_step()
        values = sorted(set(self.guesses.values()))
        if len(values) < 2:            # nothing to bet on: straight to the answer
            return self.reveal()
        self.options = [{'value': v, 'ids': sorted(pid for pid, g in self.guesses.items() if g == v)}
                        for v in values]
        self.step = 'bet'
        self.until(BET_TIME)
        self.later(BET_TIME, self.reveal)

    def reveal(self):
        self.new_step()
        self.step = 'reveal'
        answer = self.q['a']
        dist = lambda pid: abs(self.guesses[pid] - answer)
        order = sorted(self.guesses, key=dist)
        self.points = place_points(order, dist)
        self.places = places(order, dist)
        for pid, place in self.places.items():
            if place == 1:
                self.note('closest', pid)
        best = min((abs(o['value'] - answer) for o in self.options), default=None)
        for pid, choice in self.bets.items():
            if best is not None and abs(self.options[choice]['value'] - answer) == best:
                self.bonus[pid] = BET_POINTS
        for pid in self.players:
            self.score[pid] += self.points.get(pid, 0) + self.bonus.get(pid, 0)
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def check_done(self):
        active = self.active()
        if self.step == 'answer' and all(pid in self.guesses for pid in active):
            self.to_bet()
        elif self.step == 'bet' and all(pid in self.bets for pid in active):
            self.reveal()

    def input(self, pid, msg: dict):
        if pid not in self.players:
            return
        if self.step == 'answer' and pid not in self.guesses:
            value = number(msg.get('value'))
            if value is None:
                return
            self.guesses[pid] = value
        elif self.step == 'bet' and pid not in self.bets:
            choice = msg.get('choice')
            if not isinstance(choice, int) or isinstance(choice, bool) or not 0 <= choice < len(self.options):
                return
            self.bets[pid] = choice
        else:
            return
        self.check_done()

    def player_left(self, pid):
        self.check_done()

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        return {'step': self.step, 'round': self.round + 1, 'rounds': len(self.questions),
                'ends_in': self.ends_in(), 'question': self.q['q'], 'unit': self.q.get('unit'),
                'year': bool(self.q.get('year')), 'options': self.options}

    def host_view(self) -> dict:
        view = self.common()
        view['players'] = self.players
        view['scores'] = {str(k): v for k, v in self.score.items()}
        view['answered'] = list(self.guesses if self.step == 'answer' else self.bets)
        if self.step == 'reveal':
            view['answer'] = self.q['a']
            view['ranking'] = sorted(
                ({'id': pid, 'value': self.guesses.get(pid), 'points': self.points.get(pid, 0),
                  'bonus': self.bonus.get(pid, 0), 'place': self.places.get(pid),
                  'bet': self.options[self.bets[pid]]['value'] if pid in self.bets else None,
                  'total': self.score[pid]} for pid in self.players),
                key=lambda r: (r['place'] is None, r['place'] or 0, -r['total']))
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        view['mine'] = self.guesses.get(pid)
        view['bet'] = self.bets.get(pid)
        names = {p.id: p.name for p in self.room.players.values()}
        view['options'] = [dict(o, names=[names.get(i, '?') for i in o['ids']]) for o in self.options]
        if self.step == 'reveal':
            view['answer'] = self.q['a']
            view['points'] = self.points.get(pid, 0)
            view['bonus'] = self.bonus.get(pid, 0)
            view['place'] = self.places.get(pid)
            view['total'] = self.score.get(pid, 0)
        return view
