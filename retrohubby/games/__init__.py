"""Available games, in lobby order. Game names stay in English in every interface language."""
from .auction import JunkAuction
from .ballpark import Ballpark
from .brush import OneBrush
from .oddone import OddOneOut
from .panic import PanicRoom
from .reflex import ReflexRush
from .retrollion import Retrollion
from .sketch import SketchRelay
from .whosaid import WhoSaidIt
from .zoom import ZoomOut

GAMES = {game.id: game for game in (ReflexRush, Ballpark, WhoSaidIt, PanicRoom, SketchRelay,
                                     OddOneOut, JunkAuction, ZoomOut, Retrollion, OneBrush)}
