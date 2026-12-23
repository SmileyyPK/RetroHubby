"""Beat Squad: the whole group is one drum machine.

Every phone plays one drum of a shared pattern; the big screen keeps the beat and sounds each hit.
Taps are timed on the phone: it learns the computer's clock with small ping messages, so Wi-Fi delay
does not matter. A TV that plays sound late shifts everybody the same way, so the group's typical
error is measured and taken away.

Points: up to 700 for your own hits and up to 300, the same for everyone, for steps the squad hit together.
"""
from __future__ import annotations

from collections import deque
from statistics import median

from .base import Game, places

INTRO = 6.0
COUNT_IN = 4            # beats before the first note
BARS = 8
STEPS = 8               # eighth notes in a bar
TAIL = 0.7              # after the last step, for late taps
REVEAL = 8.0
PERFECT = 0.055
GOOD = 0.12
OWN, TOGETHER = 700, 300
SLOWEST, FASTEST = 88, 124      # beats per minute, first and last round

PARTS = ('kick', 'snare', 'hat', 'bell')
# Two bars each, easy to hard.
LEVELS = (
    {'kick': 'x...x...x...x...', 'snare': '..x...x...x...x.', 'hat': 'x.x.x.x.x.x.x.x.', 'bell': 'x.....x.x...x...'},
    {'kick': 'x..xx...x..xx...', 'snare': '..x...x...x...xx', 'hat': 'x.x.xxx.x.x.xxx.', 'bell': 'x.x..x..x.x..x..'},
    {'kick': 'x..xx.x.x.xxx...', 'snare': '..x..xx...x.x.xx', 'hat': 'xxx.xxx.xxx.xxxx', 'bell': 'x.xx..x..xx.x.x.'},
)


class BeatSquad(Game):
    id = 'beat'
    title = 'Beat Squad'
    awards = (('metronome', 'perfect', 'high'),)

    def begin(self):
        self.round = -1
        self.offset = self.rng.randrange(len(PARTS))
        self.errors = deque(maxlen=60)       # everybody's recent errors: the delay of the TV
        self.next_round()

    @property
    def lag(self) -> float:
        return min(.3, max(-.08, median(self.errors))) if len(self.errors) >= 6 else 0.0

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= self.rounds:
            self.stopped = True
            self.room.finish(self.standings())
            return
        part = self.round / max(1, self.rounds - 1)
        self.bpm = round(SLOWEST + (FASTEST - SLOWEST) * part)
        self.eighth = 30.0 / self.bpm
        pattern = LEVELS[min(2, 3 * self.round // self.rounds)]
        self.part = {pid: PARTS[(i + self.offset + self.round) % len(PARTS)] for i, pid in enumerate(self.players)}
        self.pattern = {p: pattern[p] for p in PARTS if p in self.part.values()}
        self.total_steps = BARS * STEPS
        self.notes = {p: [s for s in range(self.total_steps) if row[s % 16] == 'x'] for p, row in self.pattern.items()}
        self.hits = {pid: {} for pid in self.players}      # step -> value 0..1
        self.extra = {pid: 0 for pid in self.players}
        self.rows, self.sync = [], 0
        self.start = self.room.clock.now() + INTRO + COUNT_IN * 2 * self.eighth
        self.step = 'intro'
        self.until(INTRO)
        self.later(INTRO, self.play)

    def play(self):
        self.new_step()
        self.step = 'play'
        end = self.start + self.total_steps * self.eighth + TAIL - self.room.clock.now()
        self.until(end)
        self.later(end, self.reveal)

    def reveal(self):
        self.new_step()
        self.step = 'reveal'
        present = [pid for pid in self.active() if self.hits[pid]] or self.players
        together = steps = 0
        for s in range(self.total_steps):
            due = [pid for pid in present if s in self.notes[self.part[pid]]]
            if due:
                steps += 1
                together += sum(s in self.hits[pid] for pid in due) >= .75 * len(due)
        self.sync = round(100 * together / steps) if steps and any(self.hits.values()) else 0
        gained, accuracy = {}, {}
        for pid in self.players:
            own = max(0.0, sum(self.hits[pid].values()) - .5 * self.extra[pid]) / len(self.notes[self.part[pid]])
            accuracy[pid] = round(100 * own)
            gained[pid] = round(OWN * own) + (round(TOGETHER * self.sync / 100) if self.hits[pid] else 0)
            self.score[pid] += gained[pid]
        order = sorted(self.players, key=lambda pid: -gained[pid])
        place = places(order, gained.get)
        self.rows = [{'id': pid, 'place': place[pid] if gained[pid] else None, 'accuracy': accuracy[pid],
                      'points': gained[pid], 'part': self.part[pid], 'total': self.score[pid]} for pid in order]
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    # --- taps -------------------------------------------------------------------
    def input(self, pid, msg: dict):
        now = self.room.clock.now()
        ping = msg.get('ping')
        if isinstance(ping, (int, float)) and not isinstance(ping, bool):
            self.room.send_phone(pid, {'t': 'frame', 'ping': ping, 'now': now})
            return False
        tap = msg.get('tap')
        if pid not in self.players or self.step != 'play' or isinstance(tap, bool):
            return False
        if tap is not None and not isinstance(tap, (int, float)):
            return False
        # The phone's own timing, as long as it is believable.
        at = tap if tap is not None and now - .8 <= tap <= now + .1 else now
        self.hit(pid, at)
        return False

    def hit(self, pid, at: float):
        t = at - self.start
        notes = self.notes[self.part[pid]]
        nearest = min(notes, key=lambda s: abs(t - s * self.eighth))
        raw = t - nearest * self.eighth
        if t < -1.5 * self.eighth:
            return                          # tapping along with the count-in
        t -= self.lag
        if abs(raw) < .35:
            self.errors.append(raw)
        free = [s for s in notes if s not in self.hits[pid]]
        step = min(free, key=lambda s: abs(t - s * self.eighth), default=None)
        error = abs(t - step * self.eighth) if step is not None else 9
        grade = 'perfect' if error <= PERFECT else 'good' if error <= GOOD else 'miss'
        if grade == 'miss':
            self.extra[pid] += 1
        else:
            self.hits[pid][step] = 1.0 if grade == 'perfect' else .6
            self.note('perfect', pid, int(grade == 'perfect'))
        self.room.send_phone(pid, {'t': 'frame', 'grade': grade})
        self.room.send_hosts({'t': 'frame', 'id': pid, 'part': self.part[pid], 'grade': grade})

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        return {'step': self.step, 'round': self.round + 1, 'rounds': self.rounds, 'ends_in': self.ends_in(),
                'bpm': self.bpm, 'eighth': self.eighth, 'steps': self.total_steps, 'count_in': COUNT_IN,
                'sync': self.sync}

    def host_view(self) -> dict:
        view = self.common()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()}, answered=[],
                    pattern=self.pattern, parts={str(k): v for k, v in self.part.items()}, rows=self.rows,
                    beat_in=round(self.start - self.room.clock.now(), 4))
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        view.update(part=self.part[pid], pattern=self.pattern[self.part[pid]], start=self.start)
        if self.step == 'reveal':
            view['mine'] = next(row for row in self.rows if row['id'] == pid)
        return view
