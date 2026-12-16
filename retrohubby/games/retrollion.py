"""Retrollion: name a correct answer that as few people as possible would think of, and dive deep.

7 categories, 25 seconds each. Type any answer that fits; it is checked against a built-in list
(English or Polish, case, accents and "a/the" do not matter). An answer that is not on the list is
refused and you can try again until time runs out. Every listed answer has a rarity:

    Plankton 0 · Common 10 · Uncommon 30 · Rare 60 · Legendary 85 · One in a Retrollion 100

Party twist: when two or more players in the room give the same answer, it drops one rarity.
Every point is 10 metres of depth, so a perfect dive reaches 7000 m. The score is the depth.
"""
from __future__ import annotations

from .base import Game
from .sketch import clean_guess, normal

QUESTIONS = 7
ANSWER_TIME = 25.0
REVEAL = 9.0
TIERS = ('plankton', 'common', 'uncommon', 'rare', 'legendary', 'retrollion')
POINTS = (0, 10, 30, 60, 85, 100)
METRES = 10


def variants(text: str) -> set:
    """Ways a listed answer may be typed: every alias, plus without a trailing plural s."""
    out = set()
    for alias in text.split('/'):
        key = normal(alias)
        if key:
            out.add(key)
            if key.endswith('s') and len(key) > 3:
                out.add(key[:-1])
    return out


def index(category: dict) -> dict:
    """normalised text -> answer number, both languages."""
    table = {}
    for i, (en, pl, _tier) in enumerate(category['answers']):
        for key in variants(en) | variants(pl):
            table.setdefault(key, i)
    return table


def find(category: dict, text: str, table: dict | None = None):
    table = table if table is not None else index(category)
    key = normal(text)
    if key in table:
        return table[key]
    if key.endswith('s') and key[:-1] in table:
        return table[key[:-1]]
    return None


class Retrollion(Game):
    id = 'retrollion'
    title = 'Retrollion'
    content = 'retrollion'
    awards = (('diver', 'deepest', 'high'),)

    @classmethod
    def rounds_for(cls, setting: int) -> int:
        return QUESTIONS

    def begin(self):
        self.categories = self.room.deck(self.content).draw(self.rounds)
        self.round = -1
        self.next_round()

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= len(self.categories):
            self.stopped = True
            self.room.finish(self.standings())
            return
        self.category = self.categories[self.round]
        self.table = index(self.category)
        self.picked, self.tried, self.results = {}, {}, {}
        self.step = 'answer'
        self.until(ANSWER_TIME)
        self.later(ANSWER_TIME, self.reveal)

    def reveal(self):
        self.new_step()
        self.step = 'reveal'
        counts = {}
        for i in self.picked.values():
            counts[i] = counts.get(i, 0) + 1
        for pid, i in self.picked.items():
            listed = self.category['answers'][i][2]
            tier = max(0, listed - 1) if counts[i] > 1 else listed
            self.results[pid] = {'answer': i, 'tier': tier, 'listed': listed, 'shared': counts[i] > 1,
                                 'points': POINTS[tier], 'metres': POINTS[tier] * METRES}
            self.score[pid] += POINTS[tier] * METRES
            self.note('deepest', pid, POINTS[tier] * METRES, 'max')
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def input(self, pid, msg: dict):
        if pid not in self.players or self.step != 'answer' or pid in self.picked:
            return
        text = clean_guess(msg.get('text'))
        if not text:
            return
        i = find(self.category, text, self.table)
        if i is None:
            self.tried[pid] = text
            return
        self.picked[pid] = i
        if all(p in self.picked for p in self.active()):
            self.reveal()

    # --- views --------------------------------------------------------------
    def answer_text(self, i) -> dict:
        en, pl, _ = self.category['answers'][i]
        return {'en': en.split('/')[0], 'pl': pl.split('/')[0]}

    def rarest_missed(self, n=3) -> list:
        """A few top-rarity answers nobody gave, to show what was possible."""
        taken = set(self.picked.values())
        pool = [i for i, a in enumerate(self.category['answers']) if a[2] == 5 and i not in taken]
        self.rng.shuffle(pool)
        return [self.answer_text(i) for i in pool[:n]]

    def common(self) -> dict:
        return {'step': self.step, 'round': self.round + 1, 'rounds': len(self.categories), 'ends_in': self.ends_in(),
                'question': self.category['q'], 'tiers': list(TIERS), 'points': list(POINTS)}

    def host_view(self) -> dict:
        view = self.common()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()},
                    answered=list(self.picked) if self.step == 'answer' else [])
        if self.step == 'reveal':
            view['results'] = {str(pid): dict(r, text=self.answer_text(r['answer'])) for pid, r in self.results.items()}
            if not hasattr(self, '_missed') or self._missed[0] != self.round:
                self._missed = (self.round, self.rarest_missed())
            view['missed'] = self._missed[1]
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        view['depth'] = self.score.get(pid, 0)
        if self.step == 'answer':
            view['locked'] = self.answer_text(self.picked[pid]) if pid in self.picked else None
            view['refused'] = self.tried.get(pid, '')
        else:
            r = self.results.get(pid)
            view['result'] = dict(r, text=self.answer_text(r['answer'])) if r else None
        return view
