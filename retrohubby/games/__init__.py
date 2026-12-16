"""Available games. Game names stay in English in every interface language."""
from .reflex import ReflexRush

GAMES = {game.id: game for game in (ReflexRush,)}
