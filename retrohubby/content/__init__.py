"""Game content (questions, prompts) in English and Polish.

Kept outside web/ on purpose: the web folder is public to every phone, and the answers
must stay on the computer until the reveal.
"""
from __future__ import annotations

import json
from pathlib import Path

FOLDER = Path(__file__).parent


def load(name: str) -> list:
    return json.loads((FOLDER / (name + '.json')).read_text('utf-8'))


class Deck:
    """Draws items without repeats until the deck runs out, then reshuffles.
    One deck per game per room, so a second game in the evening gets new questions."""

    def __init__(self, items: list, rng):
        self.items, self.rng, self.left = list(items), rng, []

    def draw(self, n: int) -> list:
        out = []
        while len(out) < n:
            if not self.left:
                self.left = list(range(len(self.items)))
                self.rng.shuffle(self.left)
            out.append(self.items[self.left.pop()])
        return out
