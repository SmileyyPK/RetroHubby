"""Reflex Rush: short lightning challenges.

Every time is measured on the phone itself (from the moment the phone shows the
signal to the tap), so a slower Wi-Fi link does not cost anyone points.

reaction  tap the moment the screen says GO
decoy     same, but fake signals come first; tapping one is a fault
seven     a timer starts; tap when you think exactly 7.00 s have passed
mash      tap as many times as you can in 5 seconds
"""
from __future__ import annotations

from .base import Game, place_points, places

KINDS = ('reaction', 'decoy', 'seven', 'mash')
INTRO = 4.0          # challenge name and rules on the big screen
REVEAL = 6.0         # round results
REACTION_WAIT = 3.5  # after GO
SEVEN_TARGET = 7000
SEVEN_LIMIT = 14.0
MASH_COUNTDOWN = 3.0
MASH_TIME = 5.0
MASH_GRACE = 2.5     # time for the final count to arrive
MASH_MAX = 120       # 24 taps per second is already superhuman
FAKE_TIME = 0.9


def plan(rounds: int, rng) -> list:
    """A shuffled sequence that uses every kind before repeating one,
    never the same kind twice in a row."""
    out = []
    while len(out) < rounds:
        bag = list(KINDS)
        rng.shuffle(bag)
        if out and bag[0] == out[-1]:
            bag.append(bag.pop(0))
        out.extend(bag)
    return out[:rounds]


class ReflexRush(Game):
    id = 'reflex'
    title = 'Reflex Rush'
    awards = (('fastest', 'reaction', 'low'), ('masher', 'mash', 'high'))

    def begin(self):
        self.order = plan(self.rounds, self.rng)
        self.round = -1
        self.next_round()

    # --- flow ---------------------------------------------------------------
    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= len(self.order):
            self.stopped = True
            self.room.finish(self.standings())
            return
        self.kind = self.order[self.round]
        self.step = 'intro'
        self.signal = 0
        self.results = {}
        self.progress = {}
        self.points = {}
        self.places = {}
        self.until(INTRO)
        self.later(INTRO, self.play)

    def play(self):
        self.new_step()
        if self.kind in ('reaction', 'decoy'):
            self.step = 'wait'
            t = self.rng.uniform(1.5, 3.5)
            for _ in range(self.rng.randint(1, 3) if self.kind == 'decoy' else 0):
                self.later(t, self.fake)
                self.later(t + FAKE_TIME, self.unfake)
                t += FAKE_TIME + self.rng.uniform(0.8, 2.0)
            self.later(t, self.go)
            self.deadline = 0.0
        elif self.kind == 'seven':
            self.go()
        else:
            self.step = 'count'
            self.until(MASH_COUNTDOWN)
            self.later(MASH_COUNTDOWN, self.go)

    def fake(self):
        self.step = 'fake'
        self.signal += 1

    def unfake(self):
        if self.step == 'fake':
            self.step = 'wait'

    def go(self):
        self.new_step()
        self.step = 'go'
        self.signal += 1
        limit = {'seven': SEVEN_LIMIT, 'mash': MASH_TIME + MASH_GRACE}.get(self.kind, REACTION_WAIT)
        self.until(MASH_TIME if self.kind == 'mash' else limit)
        self.later(limit, self.reveal)

    def reveal(self):
        self.new_step()
        self.step = 'reveal'
        valid = [pid for pid, r in self.results.items() if not r.get('fault')]
        if self.kind == 'mash':
            key = lambda pid: -self.results[pid]['value']
        elif self.kind == 'seven':
            key = lambda pid: abs(self.results[pid]['value'] - SEVEN_TARGET)
        else:
            key = lambda pid: self.results[pid]['value']
        valid.sort(key=key)
        for pid in valid:
            if self.kind in ('reaction', 'decoy'):
                self.note('reaction', pid, self.results[pid]['value'], 'min')
            elif self.kind == 'mash':
                self.note('mash', pid, self.results[pid]['value'], 'max')
        self.points = place_points(valid, key)
        for pid, pts in self.points.items():
            self.score[pid] += pts
        self.places = places(valid, key)
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def check_done(self):
        if self.step in ('wait', 'fake', 'go', 'count') and all(pid in self.results for pid in self.active()):
            self.reveal()

    # --- phones -------------------------------------------------------------
    def input(self, pid, msg: dict):
        if pid not in self.players or pid in self.results:
            return
        step = self.step
        if msg.get('fault') in ('early', 'fake') and step in ('wait', 'fake'):
            self.results[pid] = {'fault': msg['fault']}
        elif step == 'go' and msg.get('signal') == self.signal:
            value = msg.get('value')
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value != value:
                return
            if self.kind == 'mash':
                value = int(max(0, min(MASH_MAX, value)))
                if not msg.get('final'):
                    self.progress[pid] = value
                    return
            else:
                value = round(max(0.0, min(60000.0, float(value))))
            self.results[pid] = {'value': value}
        else:
            return
        self.check_done()

    def player_left(self, pid):
        self.check_done()

    # --- views --------------------------------------------------------------
    def ranking(self) -> list:
        rows = []
        for pid in self.players:
            r = self.results.get(pid, {})
            rows.append({'id': pid, 'value': r.get('value'), 'fault': r.get('fault') or
                         (None if pid in self.results else 'none'),
                         'points': self.points.get(pid, 0), 'place': self.places.get(pid),
                         'total': self.score[pid]})
        rows.sort(key=lambda row: (row['place'] is None, row['place'] or 0, -row['total']))
        return rows

    def common(self) -> dict:
        return {'kind': self.kind, 'step': self.step, 'signal': self.signal,
                'round': self.round + 1, 'rounds': len(self.order), 'ends_in': self.ends_in(),
                'target': SEVEN_TARGET, 'mash_time': MASH_TIME}

    def host_view(self) -> dict:
        view = self.common()
        view['players'] = self.players
        view['answered'] = [pid for pid in self.results]
        view['scores'] = {str(k): v for k, v in self.score.items()}
        view['progress'] = {str(k): v for k, v in self.progress.items()}
        view['taps'] = {str(k): r['value'] for k, r in self.results.items()
                        if self.kind == 'mash' and 'value' in r}
        if self.step == 'reveal':
            view['ranking'] = self.ranking()
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        mine = self.results.get(pid)
        view['done'] = mine is not None
        view['fault'] = mine.get('fault') if mine else None
        if self.step == 'reveal':
            view['value'] = mine.get('value') if mine else None
            view['points'] = self.points.get(pid, 0)
            view['place'] = self.places.get(pid)
            view['total'] = self.score.get(pid, 0)
        return view
