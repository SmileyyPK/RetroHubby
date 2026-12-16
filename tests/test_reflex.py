import random
import tempfile
import unittest
from pathlib import Path

from retrohubby.games.base import place_points, places
from retrohubby.games.reflex import INTRO, KINDS, REVEAL, plan
from tests.helpers import host, join, make_room, send


class PlanTest(unittest.TestCase):
    def test_plan_uses_every_kind_without_repeats(self):
        for seed in range(50):
            order = plan(8, random.Random(seed))
            self.assertEqual(len(order), 8)
            self.assertEqual(set(order[:4]), set(KINDS))
            self.assertTrue(all(a != b for a, b in zip(order, order[1:])))

    def test_ties_share_place(self):
        order = ['a', 'b', 'c', 'd']
        value = {'a': 1, 'b': 1, 'c': 2, 'd': 3}
        self.assertEqual(places(order, value.get), {'a': 1, 'b': 1, 'c': 3, 'd': 4})
        self.assertEqual(place_points(order, value.get), {'a': 1000, 'b': 1000, 'c': 650, 'd': 500})


class ReflexTest(unittest.TestCase):
    def setUp(self):
        self.room, self.clock = make_room(Path(tempfile.mkdtemp()), rounds=5)
        self.h = host(self.room)
        self.a = join(self.room, 'Ala')
        self.b = join(self.room, 'Bob')
        for conn in (self.a, self.b):
            send(self.room, conn, t='ready', value=True)
        send(self.room, self.h, t='start', game='reflex')
        self.game = self.room.game

    def step(self, conn):
        return conn.last()['game']['step']

    def wait_for(self, step, limit=20.0):
        t = 0.0
        while self.room.game.step != step and t < limit:
            self.clock.advance(0.05)
            t += 0.05
        self.assertEqual(self.room.game.step, step)

    def play_round(self, kind):
        self.game.order[self.game.round] = kind
        self.game.kind = kind
        self.clock.advance(INTRO)

    def test_reaction_round(self):
        self.play_round('reaction')
        self.assertEqual(self.step(self.a), 'wait')
        self.wait_for('go')
        signal = self.a.last()['game']['signal']
        send(self.room, self.a, t='input', signal=signal, value=250)
        self.assertEqual(self.h.last()['game']['answered'], [1])
        send(self.room, self.b, t='input', signal=signal, value=310)
        # Everyone answered: results right away.
        self.assertEqual(self.step(self.h), 'reveal')
        ranking = self.h.last()['game']['ranking']
        self.assertEqual([r['id'] for r in ranking], [1, 2])
        self.assertEqual([r['points'] for r in ranking], [1000, 800])
        self.assertEqual(self.a.last()['game']['place'], 1)
        self.clock.advance(REVEAL)
        self.assertEqual(self.h.last()['game']['round'], 2)

    def test_false_start_and_stale_signal(self):
        self.play_round('reaction')
        send(self.room, self.a, t='input', fault='early')
        send(self.room, self.b, t='input', signal=99, value=1)   # wrong signal: ignored
        self.assertNotIn(2, self.game.results)
        self.wait_for('go')
        send(self.room, self.b, t='input', signal=self.game.signal, value=400)
        ranking = self.h.last()['game']['ranking']
        self.assertEqual(ranking[0]['id'], 2)
        self.assertEqual(ranking[1]['fault'], 'early')
        self.assertEqual(ranking[1]['points'], 0)

    def test_decoy_shows_fakes_first(self):
        self.play_round('decoy')
        self.wait_for('fake')
        send(self.room, self.a, t='input', fault='fake')
        self.wait_for('go')
        self.assertGreaterEqual(self.game.signal, 2)
        send(self.room, self.b, t='input', signal=self.game.signal, value=500)
        self.assertEqual(self.game.step, 'reveal')
        self.assertEqual(self.game.points, {2: 1000})

    def test_seven_closest_wins(self):
        self.play_round('seven')
        self.assertEqual(self.game.step, 'go')
        s = self.game.signal
        send(self.room, self.a, t='input', signal=s, value=7400)
        send(self.room, self.b, t='input', signal=s, value=6900)
        self.assertEqual(self.game.points, {2: 1000, 1: 800})

    def test_mash_progress_cap_and_timeout(self):
        self.play_round('mash')
        self.assertEqual(self.game.step, 'count')
        self.clock.advance(3.0)
        s = self.game.signal
        send(self.room, self.a, t='input', signal=s, value=12)
        self.assertEqual(self.h.last()['game']['progress'], {'1': 12})
        self.assertNotIn(1, self.game.results)
        send(self.room, self.a, t='input', signal=s, value=10_000, final=True)
        self.assertEqual(self.game.results[1]['value'], 120)
        for bad in ('9', True, None, float('nan')):
            send(self.room, self.b, t='input', signal=s, value=bad, final=True)
        self.assertNotIn(2, self.game.results)
        self.clock.advance(8)        # Bob never sends: the round still ends
        self.assertEqual(self.game.step, 'reveal')
        self.assertEqual(self.h.last()['game']['ranking'][1]['fault'], 'none')

    def test_disconnect_does_not_block_round(self):
        self.play_round('seven')
        self.room.disconnect(self.b)
        send(self.room, self.a, t='input', signal=self.game.signal, value=7000)
        self.assertEqual(self.game.step, 'reveal')

    def test_full_game_results_and_play_again(self):
        for _ in range(5):
            self.clock.advance(INTRO)
            self.wait_for('go')
            s = self.game.signal
            if self.game.kind == 'mash':
                send(self.room, self.a, t='input', signal=s, value=50, final=True)
                send(self.room, self.b, t='input', signal=s, value=40, final=True)
            else:
                send(self.room, self.a, t='input', signal=s, value=7000 if self.game.kind == 'seven' else 200)
                send(self.room, self.b, t='input', signal=s, value=8000 if self.game.kind == 'seven' else 300)
            self.clock.advance(REVEAL)
        self.assertEqual(self.room.phase, 'results')
        final = self.h.last()['final']
        self.assertEqual(final[0], {'id': 1, 'score': 5000, 'place': 1, 'evening': 5000})
        self.assertEqual(self.a.last()['final']['place'], 1)
        self.assertEqual(self.b.last()['me']['evening'], 4000)
        send(self.room, self.a, t='ready', value=True)
        self.assertEqual(self.room.phase, 'results')
        send(self.room, self.b, t='ready', value=True)
        self.assertEqual(self.room.phase, 'lobby')
        send(self.room, self.h, t='start', game='reflex')
        self.assertEqual(self.room.players[1].score, 0)
        self.assertEqual(self.room.players[1].evening, 5000)

    def test_back_to_lobby_stops_timers(self):
        send(self.room, self.h, t='lobby')
        self.clock.advance(60)
        self.assertEqual(self.room.phase, 'lobby')
        self.assertIsNone(self.h.last()['game'])


if __name__ == '__main__':
    unittest.main()
