"""Junk Auction: bid on absurd items whose value is hidden.

Every player starts with 1000 coins. Each round one item goes under the hammer. Only one player,
the appraiser (a different one every round), sees its true value on the phone; everyone else sees
a wide range. Bidding is live: any phone can raise, and every raise gives a few more seconds.
The winner pays their bid and gets the item's value. The appraiser earns a 20 % fee of the final
price when someone else buys, so talking the price up is part of the game.

Score at the end: coins left + value of everything won.
"""
from __future__ import annotations

from .base import Game

START_COINS = 1000
INTRO = 6.0
MIN_TIME = 15.0          # the auction lasts at least this long
EXTEND = 5.0             # after every raise at least this long remains
REVEAL = 7.0
RAISES = (10, 50, 100)
FEE = 0.2


class JunkAuction(Game):
    id = 'auction'
    title = 'Junk Auction'
    content = 'auction'
    awards = (('bargain', 'profit', 'high'),)

    def begin(self):
        self.items = self.room.deck(self.content).draw(self.rounds)
        self.coins = {pid: START_COINS for pid in self.players}
        self.won = {pid: 0 for pid in self.players}
        self.appraised = {}
        self.round = -1
        self.next_round()

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= len(self.items):
            for pid in self.players:
                self.score[pid] = self.coins[pid] + self.won[pid]
            self.stopped = True
            self.room.finish(self.standings())
            return
        self.item = self.items[self.round]
        low, high = self.item['low'], self.item['high']
        self.value = int(round(self.rng.uniform(low, high) / 10) * 10)
        here = self.active() or self.players
        fewest = min(self.appraised.get(pid, 0) for pid in here)
        self.appraiser = self.rng.choice([pid for pid in here if self.appraised.get(pid, 0) == fewest])
        self.appraised[self.appraiser] = self.appraised.get(self.appraiser, 0) + 1
        self.bid, self.leader, self.bids = 0, None, 0
        self.fee = 0
        self.step = 'intro'
        self.until(INTRO)
        self.later(INTRO, self.open)

    def open(self):
        self.new_step()
        self.step = 'bid'
        self.close_at = self.room.clock.now() + MIN_TIME
        self.schedule_close()

    def schedule_close(self):
        self.new_step()
        self.deadline = self.close_at
        self.later(max(0.0, self.close_at - self.room.clock.now()), self.sold)

    def sold(self):
        self.new_step()
        self.step = 'reveal'
        if self.leader is not None:
            self.coins[self.leader] -= self.bid
            self.won[self.leader] += self.value
            self.note('profit', self.leader, self.value - self.bid, 'max')
            if self.leader != self.appraiser and self.appraiser in self.coins:
                self.fee = int(self.bid * FEE)
                self.coins[self.appraiser] += self.fee
        self.update_scores()
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def update_scores(self):
        for pid in self.players:
            self.score[pid] = self.coins[pid] + self.won[pid]

    def input(self, pid, msg: dict):
        if pid not in self.players or self.step != 'bid':
            return
        raise_by = msg.get('raise')
        if raise_by not in RAISES or isinstance(raise_by, bool) or pid == self.leader:
            return
        amount = self.bid + raise_by
        if amount > self.coins[pid]:
            return
        self.bid, self.leader = amount, pid
        self.bids += 1
        now = self.room.clock.now()
        self.close_at = max(self.close_at, now + EXTEND)
        self.schedule_close()

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        view = {'step': self.step, 'round': self.round + 1, 'rounds': len(self.items), 'ends_in': self.ends_in(),
                'item': self.item['name'], 'low': self.item['low'], 'high': self.item['high'],
                'bid': self.bid, 'leader': self.leader, 'bids': self.bids, 'appraiser': self.appraiser}
        if self.step == 'reveal':
            view.update(value=self.value, fee=self.fee)
        return view

    def host_view(self) -> dict:
        view = self.common()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()}, answered=[],
                    coins={str(k): v for k, v in self.coins.items()})
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        view.update(coins=self.coins.get(pid, 0), won=self.won.get(pid, 0), raises=list(RAISES),
                    is_appraiser=pid == self.appraiser, total=self.score.get(pid, 0))
        if pid == self.appraiser:
            view['secret'] = self.value
        return view
