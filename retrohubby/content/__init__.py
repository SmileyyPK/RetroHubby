"""Game content (questions, prompts) in English and Polish.

Kept outside web/ on purpose: the web folder is public to every phone, and the answers
must stay on the computer until the reveal.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

FOLDER = Path(__file__).parent


def load(name: str) -> list:
    return json.loads((FOLDER / (name + '.json')).read_text('utf-8'))


def key(item) -> str:
    """A short fingerprint of one question; stays the same between versions unless the text changes."""
    text = json.dumps(item, sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(text.encode('utf-8')).hexdigest()[:12]


class Seen:
    """Content already played, kept in ~/.retrohubby/seen.json, so the next evening starts with
    questions nobody has seen yet. A deck starts over only when every item has been played."""

    def __init__(self, path: Path | None):
        self.path = path
        self.data = {}
        if path:
            try:
                data = json.loads(path.read_text('utf-8'))
                self.data = {k: list(v) for k, v in data.items() if isinstance(v, list)}
            except (OSError, ValueError, AttributeError, TypeError):
                pass

    def get(self, name: str) -> set:
        return set(self.data.get(name, []))

    def mark(self, name: str, keys: list):
        known = self.data.setdefault(name, [])
        known.extend(k for k in keys if k not in known)
        self.save()

    def reset(self, name: str):
        self.data[name] = []
        self.save()

    def save(self):
        if not self.path:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.data), 'utf-8')
            tmp.replace(self.path)
        except OSError:
            pass


class Deck:
    """Draws items without repeats until the deck runs out, then reshuffles.
    One deck per game per room, so a second game in the evening gets new questions; with a
    Seen store the next evening also skips what was played before."""

    def __init__(self, items: list, rng, seen: Seen | None = None, name: str = ''):
        self.items, self.rng, self.seen, self.name = list(items), rng, seen, name
        self.keys = [key(item) for item in self.items]
        used = seen.get(name) if seen else set()
        self.left = [i for i, k in enumerate(self.keys) if k not in used]
        if not self.left and seen:
            seen.reset(name)          # everything played: start over
        self.rng.shuffle(self.left)

    def draw(self, n: int) -> list:
        picked = []
        while len(picked) < n:
            if not self.left:
                self.left = [i for i in range(len(self.items)) if i not in picked] or list(range(len(self.items)))
                self.rng.shuffle(self.left)
                if self.seen:
                    self.seen.reset(self.name)
            picked.append(self.left.pop())
        if self.seen:
            self.seen.mark(self.name, [self.keys[i] for i in picked])
        return [self.items[i] for i in picked]
