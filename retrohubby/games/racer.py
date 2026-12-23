"""Tilt Racer: the whole track is on the big screen and every phone is a steering wheel.

Cars drive by themselves; phones only steer, by tilting where the browser allows it or by sliding a
thumb. Grass slows a car down, arrows on the road speed it up. A car stuck off the road is put back.

The race runs on the computer about 25 times a second; the big screen gets light 'frame' messages.
"""
from __future__ import annotations

import math

from .base import Game, place_points, places

INTRO = 5.0
TICK = 0.04
RACE_TIME = 90.0
LAST_CALL = 15.0        # for everybody else once the first car has finished
REVEAL = 8.0
LAPS = 2
WIDTH, HEIGHT = 160.0, 84.0
HALF = 5.0              # half of the road's width
SPEED, GRASS, BOOST = 21.0, 9.0, 31.0
BOOST_TIME = 1.1
TURN = 2.7              # radians per second with the wheel fully turned
STEER_EXPIRES = 2.0     # phones repeat the wheel position
RESCUE = 2.5            # seconds off the road before the car is put back
SPACING = 1.5

# Corners of the tracks; a smooth closed curve is drawn through them.
TRACKS = (
    ('Oval', ((40, 14), (80, 12), (120, 14), (146, 42), (120, 70), (80, 72), (40, 70), (14, 42))),
    ('Bean', ((36, 14), (76, 16), (112, 13), (146, 34), (132, 66), (100, 68), (78, 48), (56, 66), (24, 66), (13, 38))),
    ('Boomerang', ((26, 14), (70, 24), (110, 14), (146, 26), (140, 62), (112, 70), (88, 50), (62, 56), (38, 71), (14, 54), (12, 30))),
    ('Harbour', ((30, 12), (58, 14), (72, 34), (92, 34), (106, 14), (134, 13), (148, 38), (134, 68), (104, 71), (80, 58),
                 (56, 71), (26, 70), (12, 42))),
    ('Clover', ((26, 14), (52, 16), (68, 32), (90, 30), (108, 12), (138, 16), (146, 40), (124, 50), (118, 70), (86, 71),
                (72, 54), (50, 54), (36, 71), (14, 62), (13, 34))),
)


def smooth(corners, spacing: float = SPACING) -> list:
    """Closed Catmull-Rom curve as evenly spaced points."""
    n, fine = len(corners), []
    for i in range(n):
        p0, p1, p2, p3 = (corners[(i + k) % n] for k in (-1, 0, 1, 2))
        for s in range(40):
            u = s / 40
            fine.append(tuple(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u
                                    + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    legs = [math.dist(fine[i], fine[(i + 1) % len(fine)]) for i in range(len(fine))]
    count = round(sum(legs) / spacing)
    gap, out, i, run = sum(legs) / count, [], 0, 0.0
    for k in range(count):
        while run + legs[i] < k * gap:
            run += legs[i]
            i += 1
        u, a, b = (k * gap - run) / legs[i], fine[i], fine[(i + 1) % len(fine)]
        out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


class Car:
    def __init__(self, x, y, angle, at):
        self.x, self.y, self.angle = x, y, angle
        self.at = at                # road points passed since the start line, over all laps
        self.steer = self.wheel = 0.0
        self.heard = -99.0
        self.speed = self.boost = self.off = 0.0
        self.lap_start = 0.0
        self.time = None            # finish time


class TiltRacer(Game):
    id = 'racer'
    title = 'Tilt Racer'
    awards = (('leadfoot', 'lap', 'low'),)

    @classmethod
    def rounds_for(cls, setting: int) -> int:
        return {3: 2, 5: 3, 8: 5}.get(setting, setting)

    def begin(self):
        self.round = -1
        self.tracks = self.rng.sample(TRACKS, self.rounds)
        self.next_round()

    def heading(self, i: int) -> float:
        a, b = self.road[i % len(self.road)], self.road[(i + 2) % len(self.road)]
        return math.atan2(b[1] - a[1], b[0] - a[0])

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= self.rounds:
            self.stopped = True
            self.room.finish(self.standings())
            return
        self.track, corners = self.tracks[self.round]
        self.road = smooth(corners)
        n = len(self.road)
        self.pads = [n // 4, n * 5 // 8]
        grid = list(self.players)
        self.rng.shuffle(grid)
        self.cars = {}
        for slot, pid in enumerate(grid):       # two columns behind the start line
            at = -2 - 2 * (slot // 2)
            x, y = self.road[at % n]
            angle, side = self.heading(at), 2.2 if slot % 2 else -2.2
            self.cars[pid] = Car(x - math.sin(angle) * side, y + math.cos(angle) * side, angle, at)
        self.rows = []
        self.finished = []
        self.step = 'intro'
        self.until(INTRO)
        self.later(INTRO, self.go)

    def go(self):
        self.new_step()
        self.step = 'play'
        self.began = self.last = self.room.clock.now()
        for car in self.cars.values():
            car.lap_start = self.began
        self.until(RACE_TIME)
        self.later(TICK, self.tick, quiet=True)

    # --- driving ------------------------------------------------------------------
    def drive(self, pid, car, dt: float, now: float):
        n = len(self.road)
        wanted = car.steer if now - car.heard < STEER_EXPIRES else 0.0
        car.wheel += (wanted - car.wheel) * min(1.0, dt * 9)
        near = min(range(car.at - 3, car.at + 9), key=lambda i: math.dist(self.road[i % n], (car.x, car.y)))
        away = math.dist(self.road[near % n], (car.x, car.y))
        if away <= HALF + 4 and near > car.at:
            before, car.at = car.at, near
            if any(before % n <= pad < before % n + (near - before) for pad in self.pads) and away <= HALF:
                car.boost = BOOST_TIME
            if car.at // n > before // n and car.at >= n:      # over the line
                self.note('lap', pid, round(now - car.lap_start, 1), 'min')
                car.lap_start = now
                if car.at >= LAPS * n:
                    car.time = now - self.began
                    self.finished.append(pid)
                    if len(self.finished) == 1:
                        self.deadline = min(self.deadline, now + LAST_CALL)
                    self.room.push()
                    return
        grass = away > HALF
        car.off = car.off + dt if grass else 0.0
        if car.off > RESCUE:
            car.x, car.y = self.road[car.at % n]
            car.angle, car.wheel, car.speed, car.off, car.boost = self.heading(car.at), 0.0, 4.0, 0.0, 0.0
            return
        car.boost = max(0.0, car.boost - dt)
        top = GRASS if grass else BOOST if car.boost else SPEED
        car.speed += (top - car.speed) * min(1.0, dt * (5 if car.speed > top else 2.2))
        car.angle += car.wheel * TURN * dt * min(1.0, car.speed / 8)
        car.x = min(WIDTH - 2, max(2, car.x + math.cos(car.angle) * car.speed * dt))
        car.y = min(HEIGHT - 2, max(2, car.y + math.sin(car.angle) * car.speed * dt))

    def tick(self):
        now = self.room.clock.now()
        dt, self.last = min(.12, now - self.last), now
        active = set(self.active())
        for pid, car in self.cars.items():
            if car.time is None and pid in active:
                self.drive(pid, car, dt, now)
        self.room.send_hosts({'t': 'frame', 'cars': self.car_view(), 'left': round(self.ends_in())})
        if now >= self.deadline or all(self.cars[pid].time is not None for pid in active):
            self.finish_race()
            self.room.push()
        else:
            self.later(TICK, self.tick, quiet=True)

    def finish_race(self):
        self.new_step()
        self.step = 'reveal'
        n = len(self.road)
        # Finishers by time, then the others by how far they got; a car that never got going scores nothing.
        key = lambda pid: (0, self.cars[pid].time) if self.cars[pid].time is not None else (1, -self.cars[pid].at)
        order = sorted((pid for pid in self.players if self.cars[pid].time is not None or self.cars[pid].at > n // 8), key=key)
        points, place = place_points(order, key), places(order, key)
        for pid in order:
            self.score[pid] += points[pid]
        self.rows = [{'id': pid, 'place': place.get(pid), 'points': points.get(pid, 0), 'total': self.score[pid],
                      'time': round(self.cars[pid].time, 1) if self.cars[pid].time is not None else None,
                      'done': max(0, min(99, round(100 * self.cars[pid].at / (LAPS * n))))}
                     for pid in order + [pid for pid in self.players if pid not in place]]
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def input(self, pid, msg: dict):
        steer = msg.get('steer')
        if pid in self.players and isinstance(steer, (int, float)) and not isinstance(steer, bool) and -1 <= steer <= 1:
            self.cars[pid].steer, self.cars[pid].heard = float(steer), self.room.clock.now()
        return False

    # --- views --------------------------------------------------------------
    def car_view(self) -> list:
        n = len(self.road)
        return [[pid, round(c.x, 1), round(c.y, 1), round(c.angle, 2), min(LAPS, max(0, c.at) // n + 1), int(c.boost > 0)]
                for pid, c in self.cars.items()]

    def common(self) -> dict:
        return {'step': self.step, 'round': self.round + 1, 'rounds': self.rounds, 'ends_in': self.ends_in(),
                'laps': LAPS, 'track': self.track}

    def host_view(self) -> dict:
        view = self.common()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()}, answered=self.finished,
                    cars=self.car_view(), road=[[round(x, 1), round(y, 1)] for x, y in self.road], pads=self.pads,
                    half=HALF, size=[WIDTH, HEIGHT], rows=self.rows)
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        view['place'] = self.finished.index(pid) + 1 if pid in self.finished else None
        if self.step == 'reveal':
            view['mine'] = next(row for row in self.rows if row['id'] == pid)
        return view
