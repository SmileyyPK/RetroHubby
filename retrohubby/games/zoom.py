"""Zoom Out: one player photographs something nearby and says what it is; the big screen shows
an extreme close-up that slowly zooms out while everyone else types guesses.

shoot   the photographer takes a photo and names it (60 s); the others wait
zoom    the close-up zooms out (30 s); guess as often as you like, the sooner right the more points
reveal  the whole photo, its name and who got it (7 s)

The photo is shrunk on the phone, kept only in memory and only sent to the big screen.
"""
from __future__ import annotations

from .base import Game
from .sketch import clean_guess, matches

SHOOT_TIME = 60.0
ZOOM_TIME = 30.0
REVEAL = 7.0
COOLDOWN = 1.5
IMAGE_PREFIXES = ('data:image/jpeg;base64,', 'data:image/png;base64,', 'data:image/webp;base64,')
IMAGE_MAX = 92_000
FIRST = 300              # the fastest right guess gets FIRST + SPEED; later ones less
SPEED = 600
PER_GUESSER = 150        # to the photographer for every player who got it
ROUNDS = {3: 3, 5: 4, 8: 6}


class ZoomOut(Game):
    id = 'zoom'
    title = 'Zoom Out'
    awards = (('eagle', 'spotted', 'high'),)
    min_players = 3

    @classmethod
    def rounds_for(cls, setting: int) -> int:
        return ROUNDS.get(setting, 4)

    def begin(self):
        self.shot_by = {}
        self.round = -1
        self.next_round()

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= self.rounds:
            self.stopped = True
            self.room.finish(self.standings())
            return
        here = self.active() or self.players
        fewest = min(self.shot_by.get(pid, 0) for pid in here)
        self.photographer = self.rng.choice([pid for pid in here if self.shot_by.get(pid, 0) == fewest])
        self.shot_by[self.photographer] = self.shot_by.get(self.photographer, 0) + 1
        self.image, self.label = None, ''
        self.focus = (round(self.rng.uniform(.25, .75), 3), round(self.rng.uniform(.25, .75), 3))
        self.right, self.last_guess, self.cool, self.gained = {}, {}, {}, {}
        self.step = 'shoot'
        self.until(SHOOT_TIME)
        self.later(SHOOT_TIME, self.next_round)       # no photo in time: next photographer

    def start_zoom(self):
        self.new_step()
        self.step = 'zoom'
        self.started = self.room.clock.now()
        self.until(ZOOM_TIME)
        self.later(ZOOM_TIME, self.reveal)

    def reveal(self):
        self.new_step()
        self.step = 'reveal'
        if self.right:
            self.gained[self.photographer] = PER_GUESSER * len(self.right)
        for pid, pts in self.right.items():
            self.gained[pid] = pts
        for pid, pts in self.gained.items():
            self.score[pid] += pts
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def guessers(self) -> list:
        return [pid for pid in self.active() if pid != self.photographer]

    def input(self, pid, msg: dict):
        if pid not in self.players:
            return
        if self.step == 'shoot' and pid == self.photographer:
            image, label = msg.get('image'), clean_guess(msg.get('label'))
            if (not isinstance(image, str) or not image.startswith(IMAGE_PREFIXES) or len(image) > IMAGE_MAX
                    or not label):
                return
            self.image, self.label = image, label
            self.start_zoom()
        elif self.step == 'zoom' and pid != self.photographer and pid not in self.right:
            now = self.room.clock.now()
            text = clean_guess(msg.get('text'))
            if not text or self.cool.get(pid, 0) > now:
                return
            self.last_guess[pid] = text
            if matches(text, {'x': self.label}):
                left = max(0.0, 1 - (now - self.started) / ZOOM_TIME)
                self.right[pid] = int(FIRST * (1 if not self.right else .6) + SPEED * left)
                self.note('spotted', pid)
                if all(p in self.right for p in self.guessers()):
                    self.reveal()
            else:
                self.cool[pid] = now + COOLDOWN

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        return {'step': self.step, 'round': self.round + 1, 'rounds': self.rounds, 'ends_in': self.ends_in(),
                'photographer': self.photographer, 'zoom_time': ZOOM_TIME}

    def host_view(self) -> dict:
        view = self.common()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()},
                    answered=list(self.right))
        if self.step in ('zoom', 'reveal'):
            view.update(image=self.image, focus=self.focus,
                        elapsed=round(min(ZOOM_TIME, self.room.clock.now() - self.started), 2))
        if self.step == 'reveal':
            view.update(label=self.label, gained={str(k): v for k, v in self.gained.items()},
                        right=list(self.right))
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        view['is_photographer'] = pid == self.photographer
        view['name'] = self.room.players[self.photographer].name if self.photographer in self.room.players else ''
        if self.step == 'zoom':
            view.update(got_it=pid in self.right, last=self.last_guess.get(pid, ''),
                        cool=round(max(0.0, self.cool.get(pid, 0) - self.room.clock.now()), 2),
                        found=len(self.right))
            if pid == self.photographer:
                view['label'] = self.label
        if self.step == 'reveal':
            view.update(label=self.label, gained=self.gained.get(pid, 0), total=self.score.get(pid, 0))
        return view
