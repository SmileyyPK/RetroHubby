"""Available games, in lobby order. Game names stay in English in every interface language."""
from .ballpark import Ballpark
from .reflex import ReflexRush
from .whosaid import WhoSaidIt

GAMES = {game.id: game for game in (ReflexRush, Ballpark, WhoSaidIt)}
