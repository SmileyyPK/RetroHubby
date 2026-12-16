"""Available games, in lobby order. Game names stay in English in every interface language."""
from .ballpark import Ballpark
from .panic import PanicRoom
from .reflex import ReflexRush
from .sketch import SketchRelay
from .whosaid import WhoSaidIt

GAMES = {game.id: game for game in (ReflexRush, Ballpark, WhoSaidIt, PanicRoom, SketchRelay)}
