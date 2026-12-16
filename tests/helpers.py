import json
import random

from retrohubby.clock import ManualScheduler
from retrohubby.room import Room
from retrohubby.settings import Settings


class FakeConn:
    def __init__(self):
        self.sent = []
        self.closed = False

    def send(self, text):
        if self.closed:
            return False
        self.sent.append(json.loads(text))
        return True

    def close(self):
        self.closed = True

    def last(self, kind='state'):
        return next(m for m in reversed(self.sent) if m['t'] == kind)


def make_room(tmp, rounds=3, seed=1):
    settings = Settings(tmp / 'settings.json')
    settings.update({'rounds': rounds})
    clock = ManualScheduler()
    room = Room(settings, clock=clock, rng=random.Random(seed), code='BCDF')
    return room, clock


def send(target, conn, loopback=False, **msg):
    target.handle(conn, json.dumps(msg), loopback)


def host(room):
    conn = FakeConn()
    send(room, conn, True, t='host', token=room.host_token)
    return conn


def join(room, name, token=None):
    conn = FakeConn()
    send(room, conn, t='join', room=room.code, name=name, token=token)
    return conn
