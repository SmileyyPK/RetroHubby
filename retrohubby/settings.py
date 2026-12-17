"""Host settings saved between runs in ~/.retrohubby/settings.json."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULTS = {'lang': 'en', 'rounds': 5, 'max_players': 8, 'volume': 75, 'scale': 100, 'motion': True}
ROUNDS = (3, 5, 8)
LOBBY_SIZES = (8, 10, 12, 14, 16)
VOLUMES = (0, 25, 50, 75, 100)
SCALES = (100, 115)               # game-screen text size in percent, for a TV across the room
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
        for key, allowed in (('max_players', LOBBY_SIZES), ('volume', VOLUMES), ('scale', SCALES)):
            if values.get(key) in allowed and not isinstance(values.get(key), bool):
                self.data[key] = values[key]
        if isinstance(values.get('sound'), bool) and 'volume' not in values:
            # Versions before 0.5 had only sound on/off.
            if not values['sound']:
                self.data['volume'] = 0
            elif not self.data['volume']:
                self.data['volume'] = DEFAULTS['volume']
        if isinstance(values.get('motion'), bool):
            self.data['motion'] = values['motion']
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
