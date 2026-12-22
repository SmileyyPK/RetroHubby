"""One Brush: everybody holds the same brush.

The big screen shows a dotted shape and one brush. Every phone steers a single direction (with
2 or 3 players somebody gets two), so the group has to talk to follow the line. From 5 players one
phone is in charge of the colour: the shape has two colours and the brush must be switched halfway.

Directions held by several players are strongest when all of them press. If a phone drops out, its
direction goes to somebody else until it is back. Everyone shares the result of every shape.

The brush moves on the computer; only the big screen gets the light 'frame' messages.
"""
from __future__ import annotations

import math

from .base import Game

INTRO = 5.0
PAINT_TIME = 50.0
REVEAL = 6.0
TICK = 0.04
SPEED = 16.0            # canvas units per second (the canvas is 100 x 100)
ON_LINE = 4.5           # this close to the line counts as painted
DONE = 0.985            # the shape is finished when this much is covered
HOLD_EXPIRES = 1.5      # phones repeat what they hold; silence means the finger is up
POINTS = 10             # per percent
PER_SECOND = 5          # for time left on a finished shape
STARS = (45, 70, 88)

DIRECTIONS = ('up', 'down', 'left', 'right')
VECTORS = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}
COLOR = 'color'
COLOR_FROM = 5          # players needed for the colour job

# One continuous line each, easy to hard. (level, English, Polish, points)
SHAPES = (
    (1, 'Square', 'Kwadrat', ((25, 25), (75, 25), (75, 75), (25, 75), (25, 25))),
    (1, 'Stairs', 'Schody', ((15, 80), (35, 80), (35, 60), (55, 60), (55, 40), (75, 40), (75, 20))),
    (1, 'Cup', 'Kubek', ((25, 25), (25, 78), (65, 78), (65, 25), (25, 25))),
    (1, 'Snake', 'Wąż', ((20, 20), (80, 20), (80, 45), (20, 45), (20, 70), (80, 70))),
    (1, 'Podium', 'Podium', ((15, 80), (15, 60), (38, 60), (38, 40), (62, 40), (62, 65), (85, 65), (85, 80))),
    (2, 'House', 'Dom', ((25, 80), (25, 45), (50, 20), (75, 45), (75, 80), (25, 80))),
    (2, 'Diamond', 'Diament', ((50, 82), (18, 50), (38, 30), (62, 30), (82, 50), (50, 82))),
    (2, 'Lightning', 'Błyskawica', ((62, 15), (32, 45), (62, 45), (30, 82))),
    (2, 'Mountains', 'Góry', ((10, 75), (35, 40), (50, 60), (68, 30), (90, 75), (10, 75))),
    (2, 'Boat', 'Łódka', ((50, 62), (50, 18), (80, 55), (50, 55), (50, 65), (85, 65), (70, 82), (30, 82), (15, 65), (50, 65))),
    (2, 'Crown', 'Korona', ((20, 78), (20, 30), (35, 50), (50, 25), (65, 50), (80, 30), (80, 78), (20, 78))),
    (3, 'Heart', 'Serce', ((50, 82), (18, 48), (18, 32), (30, 22), (42, 24), (50, 36), (58, 24), (70, 22),
                           (82, 32), (82, 48), (50, 82))),
    (3, 'Fish', 'Ryba', ((85, 28), (65, 50), (45, 70), (28, 66), (14, 50), (28, 34), (45, 30), (65, 50), (85, 72), (85, 28))),
    (3, 'Christmas tree', 'Choinka', ((45, 85), (45, 72), (18, 72), (36, 50), (26, 50), (50, 16), (74, 50), (64, 50),
                                    (82, 72), (55, 72), (55, 85), (45, 85))),
    (3, 'Key', 'Klucz', ((85, 62), (85, 50), (42, 50), (42, 38), (30, 30), (16, 38), (16, 62), (30, 70), (42, 62),
                         (42, 50), (70, 50), (70, 64))),
    (3, 'Star', 'Gwiazda', ((50, 14), (60, 38), (86, 40), (66, 57), (73, 83), (50, 68), (27, 83), (34, 57),
                            (14, 40), (40, 38), (50, 14))),
)


def lengths(points) -> list:
    return [math.dist(a, b) for a, b in zip(points, points[1:])]


def split_at(points) -> int:
    """The corner nearest the middle of the line, where the second colour starts."""
    legs = lengths(points)
    half, run, best = sum(legs) / 2, 0.0, (1e9, 1)
    for i, leg in enumerate(legs[:-1], 1):
        run += leg
        best = min(best, (abs(run - half), i))
    return best[1]


def sample(points, split=None) -> list:
    """Points about one unit apart along the line: (x, y, colour)."""
    out = []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        color = 1 if split is not None and i >= split else 0
        n = max(1, round(math.dist(a, b)))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, color) for k in range(n)]
    out.append((*points[-1], out[-1][2]))
    return out


def deal(players: list, turn: int) -> dict:
    """pid -> jobs. Everyone gets something, every direction has a holder; jobs rotate every round."""
    n = len(players)
    order = [players[(i + turn) % n] for i in range(n)]
    jobs = {pid: [] for pid in players}
    if n >= COLOR_FROM:
        jobs[order.pop()].append(COLOR)
    # up, left, down, right: with 2 players each gets one vertical and one horizontal pair half.
    ring = ('up', 'left', 'right', 'down')
    for i in range(max(4, len(order))):
        jobs[order[i % len(order)]].append(ring[i % 4])
    return jobs


class OneBrush(Game):
    id = 'brush'
    title = 'One Brush'
    awards = (('steady', 'steady', 'high'),)

    def begin(self):
        self.round = -1
        self.offset = self.rng.randrange(len(self.players))
        self.shapes = self.pick_shapes()
        self.next_round()

    def pick_shapes(self) -> list:
        """Harder as the game goes on, no repeats."""
        pools = {level: [s for s in SHAPES if s[0] == level] for level in (1, 2, 3)}
        for pool in pools.values():
            self.rng.shuffle(pool)
        levels = sorted(1 + (3 * i) // self.rounds for i in range(self.rounds))
        return [pools[level].pop() for level in levels]

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= self.rounds:
            self.stopped = True
            self.room.finish(self.standings())
            return
        _, en, pl, self.points = self.shapes[self.round]
        self.name = {'en': en, 'pl': pl}
        self.jobs = deal(self.players, self.offset + self.round)
        self.split = split_at(self.points) if len(self.players) >= COLOR_FROM else None
        self.line = sample(self.points, self.split)
        self.painted = [False] * len(self.line)
        self.x, self.y = map(float, self.points[0])
        self.color = 0
        self.trail = [[self.x, self.y, 0]]
        self.good = self.total = 0.0      # painted distance: on the line / all of it
        self.held = {}                    # pid -> (directions, time of the last message)
        self.lit = []
        self.result = None
        self.mark()
        self.step = 'intro'
        self.until(INTRO)
        self.later(INTRO, self.paint)

    def paint(self):
        self.new_step()
        self.step = 'play'
        self.until(PAINT_TIME)
        self.last = self.room.clock.now()
        self.later(TICK, self.tick, quiet=True)

    # --- who steers what ------------------------------------------------------
    def holders(self) -> dict:
        """Jobs of connected players; a job nobody is there for goes to the least busy one."""
        active = self.active()
        jobs = {pid: list(self.jobs[pid]) for pid in active}
        if active:
            for job in DIRECTIONS + ((COLOR,) if self.split is not None else ()):
                if not any(job in mine for mine in jobs.values()):
                    jobs[min(active, key=lambda pid: len(jobs[pid]))].append(job)
        return jobs

    def forces(self, now: float):
        """direction -> strength 0..1, and who is pressing it."""
        out, pressing = {}, {}
        jobs = self.holders()
        for d in DIRECTIONS:
            team = [pid for pid, mine in jobs.items() if d in mine]
            on = [pid for pid in team if pid in self.held and d in self.held[pid][0]
                  and now - self.held[pid][1] < HOLD_EXPIRES]
            if on:
                out[d] = .6 + .4 * len(on) / len(team)
                pressing[d] = on
        return out, pressing

    # --- painting ---------------------------------------------------------------
    def mark(self) -> bool:
        """Cover the line under the brush. True if the brush is on it, in the right colour."""
        on = False
        for i, (x, y, color) in enumerate(self.line):
            if color == self.color and abs(x - self.x) <= ON_LINE and abs(y - self.y) <= ON_LINE \
                    and math.hypot(x - self.x, y - self.y) <= ON_LINE:
                self.painted[i] = on = True
        return on

    def cover(self) -> float:
        return sum(self.painted) / len(self.painted)

    def neat(self) -> float:
        return self.good / self.total if self.total else 1.0

    def percent(self) -> int:
        return round(100 * min(1.0, self.cover() / DONE) * self.neat())

    def tick(self):
        now = self.room.clock.now()
        dt, self.last = min(.12, now - self.last), now
        force, pressing = self.forces(now)
        dx = sum(VECTORS[d][0] * f for d, f in force.items())
        dy = sum(VECTORS[d][1] * f for d, f in force.items())
        x = min(97.0, max(3.0, self.x + dx * SPEED * dt))
        y = min(97.0, max(3.0, self.y + dy * SPEED * dt))
        moved = math.hypot(x - self.x, y - self.y)
        add = []
        if moved > 1e-6:
            self.x, self.y = x, y
            add = [[round(x, 1), round(y, 1), self.color]]
            self.trail += add
            self.total += moved
            if self.mark():
                self.good += moved
                for pid in {pid for team in pressing.values() for pid in team}:
                    self.note('steady', pid, dt)
        lit = sorted(force)
        if add or lit != self.lit:
            self.lit = lit
            self.room.send_hosts({'t': 'frame', 'add': add, 'lit': lit, 'cover': round(100 * self.cover())})
        if self.cover() >= DONE or now >= self.deadline:
            self.finish_shape()
            self.room.push()
        else:
            self.later(TICK, self.tick, quiet=True)

    def finish_shape(self):
        left = int(self.ends_in()) if self.cover() >= DONE else 0
        self.new_step()
        self.step = 'reveal'
        self.lit = []
        percent = self.percent()
        gain = POINTS * percent + PER_SECOND * left
        self.result = {'percent': percent, 'cover': round(100 * min(1.0, self.cover() / DONE)),
                       'neat': round(100 * self.neat()), 'gain': gain, 'left': left,
                       'stars': sum(percent >= s for s in STARS), 'name': self.name}
        for pid in self.players:
            self.score[pid] += gain
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def input(self, pid, msg: dict):
        """Holding a direction changes nothing on the phones, so it returns False: no state push."""
        if pid not in self.players or self.step != 'play':
            return False
        mine = self.holders().get(pid, [])
        if msg.get('swap') is True and COLOR in mine:
            self.color = 1 - self.color
            return True
        hold = msg.get('hold')
        if isinstance(hold, list):
            self.held[pid] = ({d for d in DIRECTIONS if d in hold and d in mine}, self.room.clock.now())
        return False

    def player_left(self, pid):
        self.held.pop(pid, None)

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        return {'step': self.step, 'round': self.round + 1, 'rounds': self.rounds,
                'ends_in': self.ends_in(), 'color': self.color, 'colors': 1 if self.split is None else 2,
                'result': self.result}

    def host_view(self) -> dict:
        view = self.common()
        jobs = self.holders()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()}, answered=[],
                    shape=self.points, split=self.split, trail=self.trail, lit=self.lit,
                    cover=round(100 * self.cover()),
                    jobs={job: [pid for pid in self.players if job in jobs.get(pid, [])]
                          for job in DIRECTIONS + (COLOR,)})
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        mine = self.holders().get(pid, [])
        view['jobs'] = [job for job in DIRECTIONS + (COLOR,) if job in mine]
        if COLOR not in mine:
            view['color'] = 0       # does not concern this phone: keep its buttons still
        if self.step == 'reveal':
            view['total'] = self.score.get(pid, 0)
        return view
