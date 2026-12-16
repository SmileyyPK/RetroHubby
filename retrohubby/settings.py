"""Host settings saved between runs in ~/.retrohubby/settings.json."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULTS = {'lang': 'en', 'rounds': 5, 'sound': True, 'max_players': 8}
ROUNDS = (3, 5, 8)
LOBBY_SIZES = (8, 10, 12, 14, 16)
LANGS = ('en', 'pl')


def folder() -> Path:
    return Path.home() / '.retrohubby'


class Settings:
    def __init__(self, path: Path | None = None):
        self.path = path or folder() / 'settings.json'
        self.data = dict(DEFAULTS)
        try:
            self.update(json.loads(self.path.read_text('utf-8')), save=False)
        except (OSError, ValueError, AttributeError):
            pass

    def __getitem__(self, key):
        return self.data[key]

    def update(self, values: dict, save: bool = True):
        """Apply only known keys with valid values; anything else is ignored."""
        if values.get('lang') in LANGS:
            self.data['lang'] = values['lang']
        if values.get('rounds') in ROUNDS:
            self.data['rounds'] = values['rounds']
        if values.get('max_players') in LOBBY_SIZES and not isinstance(values.get('max_players'), bool):
            self.data['max_players'] = values['max_players']
        if isinstance(values.get('sound'), bool):
            self.data['sound'] = values['sound']
        if save:
            self.save()

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.data, indent=2), 'utf-8')
            tmp.replace(self.path)
        except OSError:
            pass
