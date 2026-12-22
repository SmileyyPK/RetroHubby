"""What every party game implements. The room owns players and connections; a game
only keeps its own round state and calls room.finish() with the final standings."""
from __future__ import annotations

import random

# Points by place in a round (ties share the better place).
POINTS = (1000, 800, 650, 500, 400, 300, 200, 100)


def places(order: list, key) -> dict:
    """order: ids sorted best first; key(id) gives the value compared for ties.
    Returns 1-based places, equal values share the better place."""
    result, place, last = {}, 0, object()
    for i, pid in enumerate(order):
        value = key(pid)
        if value != last:
            place, last = i + 1, value
        result[pid] = place
    return result


def place_points(order: list, key) -> dict:
    return {pid: POINTS[min(p, len(POINTS)) - 1] for pid, p in places(order, key).items()}


class Game:
    id = ''
    title = ''          # shown as is in every language
    min_players = 2
    content = None      # name of a file in retrohubby/content, drawn through room.deck()
    awards = ()         # (award key, stat, 'high' | 'low'): who gets a title at the end

    @classmethod
    def rounds_for(cls, setting: int) -> int:
        """Rounds for the 3 / 5 / 8 setting; long games scale it down."""
        return setting

    def __init__(self, room, players: list, rounds: int, rng: random.Random | None = None):
        self.room = room
        self.players = list(players)
        self.rounds = self.rounds_for(rounds)
        self.rng = rng or random.Random()
        self.score = {pid: 0 for pid in self.players}
        self.gen = 0
        self.stopped = False
        self.cancels = []
        self.deadline = 0.0
        self.stats = {}     # stat -> {pid: value}, for the awards

    # --- timers -------------------------------------------------------------
    def later(self, delay: float, fn, quiet: bool = False):
        """quiet: no state push afterwards (for a fast tick that talks to the big screen itself)."""
        gen = self.gen

        def run():
            with self.room.lock:
                if self.stopped or gen != self.gen:
                    return
                fn()
                if not quiet:
                    self.room.push()
        self.cancels.append(self.room.clock.later(delay, run))

    def until(self, delay: float):
        """Shown as a countdown on the big screen."""
        self.deadline = self.room.clock.now() + delay

    def new_step(self):
        """Invalidate every pending timer of the previous step."""
        self.gen += 1
        for cancel in self.cancels:
            cancel()
        self.cancels = []

    def stop(self):
        self.stopped = True
        self.new_step()

    def ends_in(self) -> float:
        return max(0.0, round(self.deadline - self.room.clock.now(), 2))

    # --- helpers ------------------------------------------------------------
    def active(self) -> list:
        """Players of this game who are still connected."""
        return [pid for pid in self.players
                if pid in self.room.players and self.room.players[pid].connected]

    def standings(self) -> list:
        order = sorted(self.players, key=lambda pid: -self.score[pid])
        place = places(order, lambda pid: self.score[pid])
        return [{'id': pid, 'score': self.score[pid], 'place': place[pid]} for pid in order]

    # --- awards -------------------------------------------------------------
    def note(self, stat: str, pid, value=1, how: str = 'sum'):
        """Count something for the awards: how = sum | max | min."""
        table = self.stats.setdefault(stat, {})
        if pid not in table or how == 'sum':
            table[pid] = table.get(pid, 0) + value if how == 'sum' else value
        elif how == 'max':
            table[pid] = max(table[pid], value)
        else:
            table[pid] = min(table[pid], value)

    def winners(self) -> list:
        """The game's awards: [{'key', 'game', 'ids', 'value'}]; ties share an award."""
        out = []
        for key, stat, better in self.awards:
            table = {pid: v for pid, v in self.stats.get(stat, {}).items() if pid in self.room.players}
            if not table:
                continue
            best = max(table.values()) if better == 'high' else min(table.values())
            if better == 'high' and best <= 0:
                continue
            out.append({'key': key, 'game': self.id, 'value': best,
                        'ids': sorted(pid for pid, v in table.items() if v == best)})
        return out

    # --- to override --------------------------------------------------------
    def begin(self):
        raise NotImplementedError

    def input(self, pid, msg: dict):
        """Return False when nothing on any screen changed, so no state is pushed."""

    def player_left(self, pid):
        pass

    def host_view(self) -> dict:
        return {}

    def phone_view(self, pid) -> dict:
        return {}
