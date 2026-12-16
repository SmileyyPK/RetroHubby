"""Sketch Relay: prompt → drawing → guess → drawing → guess…

Every player starts a chain with a secret prompt and draws it. The phones then pass the
chains along: guess what the previous player drew, draw what the previous player guessed.
All chains move at the same time. At the end the big screen replays each chain.

Points: a guess that matches the chain's prompt gives +GUESS to the guesser and to the player
who drew it; a chain that ends on the right word gives +FINISH to everyone in it.
"""
from __future__ import annotations

import re
import unicodedata

from .base import Game

DRAW_TIME = 60.0
GUESS_TIME = 25.0
SHOW_BASE = 5.0
SHOW_PER_ITEM = 2.5
GUESS = 300
FINISH = 200
GUESS_MAX = 40
IMAGE_PREFIX = 'data:image/png;base64,'
IMAGE_MAX = 90_000
RELAYS = {3: 1, 5: 1, 8: 2}
MAX_SHOWN = 8           # a big group replays 8 chains, those with right guesses first
ARTICLES = {'a', 'an', 'the'}


def clean_guess(value) -> str:
    if not isinstance(value, str):
        return ''
    return ' '.join(''.join(ch if ch.isprintable() else ' ' for ch in value).split())[:GUESS_MAX]


def normal(text: str) -> str:
    text = unicodedata.normalize('NFKD', text.casefold().replace('ł', 'l'))
    text = ''.join(ch for ch in text if not unicodedata.combining(ch))
    words = [w for w in re.split(r'[^a-z0-9]+', text) if w and w not in ARTICLES]
    return ' '.join(words)


def matches(guess: str, prompt: dict) -> bool:
    """Lenient: case, accents and articles do not matter; containing the whole prompt counts."""
    g = normal(guess)
    if not g:
        return False
    for text in prompt.values():
        p = normal(text)
        if g == p or (len(p) >= 4 and p in g) or (len(g) >= 4 and g in p and len(g) >= len(p) * .6):
            return True
    return False


def steps_for(n: int) -> int:
    """Even, so every chain ends on a guess; at most 6 and never back to its starter."""
    k = min(n, 6)
    return k - k % 2


class SketchRelay(Game):
    id = 'sketch'
    title = 'Sketch Relay'
    min_players = 3
    content = 'sketch'
    awards = (('artist', 'drawn', 'high'),)

    @classmethod
    def rounds_for(cls, setting: int) -> int:
        return RELAYS.get(setting, 1)

    def begin(self):
        self.round = -1
        self.next_round()

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= self.rounds:
            self.stopped = True
            self.room.finish(self.standings())
            return
        self.order = [pid for pid in self.players if pid in self.room.players]
        self.rng.shuffle(self.order)
        prompts = self.room.deck(self.content).draw(len(self.order))
        self.chains = [{'owner': pid, 'prompt': prompts[i], 'items': []} for i, pid in enumerate(self.order)]
        self.steps = steps_for(len(self.order))
        self.s = -1
        self.next_step()

    # --- the relay ---------------------------------------------------------------
    def chain_of(self, pid):
        """Index of the chain this player works on in the current step."""
        j = self.order.index(pid)
        return (j - self.s) % len(self.order)

    def next_step(self):
        self.new_step()
        self.s += 1
        if self.s >= self.steps:
            return self.show_start()
        self.step = 'draw' if self.s % 2 == 0 else 'guess'
        self.submitted = {}
        limit = DRAW_TIME if self.step == 'draw' else GUESS_TIME
        self.until(limit)
        self.later(limit, self.end_step)

    def end_step(self):
        for pid in self.order:
            chain = self.chains[self.chain_of(pid)]
            value = self.submitted.get(pid)
            chain['items'].append({'kind': self.step, 'by': pid, 'value': value})
        self.next_step()

    def show_start(self):
        self.score_chains()
        if len(self.chains) > MAX_SHOWN:
            order = sorted(range(len(self.chains)), key=lambda i: (-len(self.chains[i]['gained']), self.rng.random()))
            self.chains = [self.chains[i] for i in sorted(order[:MAX_SHOWN])]
        self.shown = -1
        self.show_next()

    def score_chains(self):
        for chain in self.chains:
            chain['gained'] = {}
            items = chain['items']
            for k, item in enumerate(items):
                if item['kind'] == 'guess' and item['value'] and matches(item['value'], chain['prompt']):
                    item['right'] = True
                    if k and items[k - 1]['kind'] != 'guess':
                        self.note('drawn', items[k - 1]['by'])
                    for pid in (item['by'], items[k - 1]['by']):
                        chain['gained'][pid] = chain['gained'].get(pid, 0) + GUESS
            if items and items[-1].get('right'):
                for pid in {chain['owner']} | {i['by'] for i in items}:
                    chain['gained'][pid] = chain['gained'].get(pid, 0) + FINISH
            for pid, pts in chain['gained'].items():
                if pid in self.score:
                    self.score[pid] += pts

    def show_next(self):
        self.new_step()
        self.shown += 1
        if self.shown >= len(self.chains):
            return self.next_round()
        self.step = 'show'
        limit = SHOW_BASE + SHOW_PER_ITEM * len(self.chains[self.shown]['items'])
        self.until(limit)
        self.later(limit, self.show_next)

    def check_done(self):
        if self.step in ('draw', 'guess') and all(pid in self.submitted for pid in self.active() if pid in self.order):
            self.end_step()

    def input(self, pid, msg: dict):
        if pid not in self.order or pid in self.submitted:
            return
        if self.step == 'draw':
            image = msg.get('image')
            if not isinstance(image, str) or not image.startswith(IMAGE_PREFIX) or len(image) > IMAGE_MAX:
                return
            self.submitted[pid] = image
        elif self.step == 'guess':
            text = clean_guess(msg.get('text'))
            if not text:
                return
            self.submitted[pid] = text
        else:
            return
        self.check_done()

    def player_left(self, pid):
        self.check_done()

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        return {'step': self.step, 'round': self.round + 1, 'rounds': self.rounds,
                'ends_in': self.ends_in(), 'stage': self.s + 1, 'stages': self.steps}

    def host_view(self) -> dict:
        view = self.common()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()},
                    answered=list(self.submitted) if self.step in ('draw', 'guess') else [])
        if self.step == 'show':
            chain = self.chains[self.shown]
            view.update(chain={'owner': chain['owner'], 'prompt': chain['prompt'], 'items': chain['items'],
                               'gained': {str(k): v for k, v in chain['gained'].items()}},
                        chain_no=self.shown + 1, chains=len(self.chains))
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        if pid not in self.order:
            return view
        view['done'] = pid in getattr(self, 'submitted', {}) and self.step in ('draw', 'guess')
        if self.step in ('draw', 'guess') and not view['done']:
            chain = self.chains[self.chain_of(pid)]
            if self.step == 'draw':
                view['task'] = {'prompt': chain['prompt']} if self.s == 0 else {'text': chain['items'][-1]['value'] or ''}
            else:
                view['task'] = {'image': chain['items'][-1]['value']}
        if self.step == 'show':
            view['total'] = self.score.get(pid, 0)
            view['gained'] = sum(c['gained'].get(pid, 0) for c in self.chains)
        return view
