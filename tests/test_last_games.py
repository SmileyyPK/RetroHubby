"""Beat Squad, Tilt Racer and Pin Drop."""
import math
import unittest

from retrohubby.content import load
from retrohubby.games import beat, pindrop, racer
from tests.helpers import send
from tests.test_party_games import start

MANY = tuple('P%d' % i for i in range(16))


class BeatTest(unittest.TestCase):
    def play(self, names=('Ala', 'Bob', 'Cid')):
        room, clock, h, phones = start('beat', names=names)
        clock.advance(beat.INTRO)
        self.assertEqual(room.game.step, 'play')
        return room, clock, h, phones, room.game

    def drum(self, room, clock, who, late=0.0, skip=0):
        """Everyone in `who` taps all their notes, `late` seconds after the beat."""
        game = room.game
        taps = sorted((game.start + s * game.eighth + late, pid) for pid in who
                      for s in game.notes[game.part[pid]][skip:])
        for at, pid in taps:
            clock.advance(max(0, at - clock.now()))
            send(room, room.players[pid].conn, t='input', tap=at)

    def test_patterns(self):
        for level in beat.LEVELS:
            self.assertEqual(set(level), set(beat.PARTS))
            for row in level.values():
                self.assertEqual(len(row), 16)
                self.assertGreaterEqual(row.count('x'), 4)
        self.assertGreater(30 / beat.FASTEST, 2 * beat.GOOD)     # one tap fits only one note

    def test_perfect_squad_gets_everything(self):
        room, clock, h, phones, game = self.play()
        self.drum(room, clock, game.players)
        clock.advance(2)
        self.assertEqual(game.step, 'reveal')
        self.assertEqual(game.sync, 100)
        self.assertEqual(set(game.score.values()), {beat.OWN + beat.TOGETHER})
        self.assertEqual(phones[0].last()['game']['mine']['accuracy'], 100)

    def test_late_tv_is_measured_and_taken_away(self):
        room, clock, h, phones, game = self.play()
        self.drum(room, clock, game.players, late=.18)
        self.assertAlmostEqual(game.lag, .18, places=2)
        clock.advance(2)
        self.assertGreater(min(game.score.values()), 750)

    def test_mashing_does_not_pay(self):
        room, clock, h, phones, game = self.play()
        while game.step == 'play':
            send(room, phones[0], t='input', tap=clock.now())
            clock.advance(.07)
        self.assertLess(game.rows[0]['accuracy'], 45)

    def test_taps_are_answered_without_pushing_state(self):
        room, clock, h, phones, game = self.play()
        clock.advance(game.start - clock.now())
        states = sum(m['t'] == 'state' for m in phones[1].sent)
        send(room, phones[0], t='input', tap=clock.now() + 99)      # nonsense time: counted as now
        self.assertIn(phones[0].last('frame')['grade'], ('perfect', 'miss'))
        self.assertEqual(h.last('frame')['id'], 1)
        self.assertEqual(sum(m['t'] == 'state' for m in phones[1].sent), states)
        send(room, phones[0], t='input', ping=12.5)
        self.assertEqual(phones[0].last('frame'), {'t': 'frame', 'ping': 12.5, 'now': clock.now()})
        for bad in ('x', [1], True, {}):
            send(room, phones[0], t='input', tap=bad)

    def test_every_drum_is_used_and_silence_scores_nothing(self):
        room, clock, h, phones, game = self.play(MANY)
        self.assertEqual(set(game.part.values()), set(beat.PARTS))
        clock.advance(400)
        self.assertEqual(room.phase, 'results')
        self.assertEqual({row['score'] for row in room.final}, {0})


def wheel(game, pid):
    """Steer like a careful driver: towards the road a little ahead."""
    car, n = game.cars[pid], len(game.road)
    x, y = game.road[(car.at + 5) % n]
    turn = (math.atan2(y - car.y, x - car.x) - car.angle + math.pi) % (2 * math.pi) - math.pi
    return max(-1, min(1, turn * 1.6))


class RacerTest(unittest.TestCase):
    def play(self, names=('Ala', 'Bob', 'Cid'), track=None):
        room, clock, h, phones = start('racer', names=names)
        if track is not None:
            room.game.tracks[0] = track
            room.game.round = -1
            room.game.next_round()
        clock.advance(racer.INTRO)
        self.assertEqual(room.game.step, 'play')
        return room, clock, h, phones, room.game

    def race(self, room, clock, who):
        game = room.game
        while game.step == 'play':
            for pid in who:
                send(room, room.players[pid].conn, t='input', steer=wheel(game, pid))
            clock.advance(.08)

    def test_every_track_can_be_driven_and_stays_on_screen(self):
        for track in racer.TRACKS:
            road = racer.smooth(track[1])
            self.assertTrue(all(racer.HALF < x < racer.WIDTH - racer.HALF and racer.HALF < y < racer.HEIGHT - racer.HALF
                                for x, y in road), track[0])
            n = len(road)
            self.assertTrue(all(math.dist(road[i], road[j]) > 2 * racer.HALF + 3 for i in range(n)
                                for j in range(i + 14, n) if n - (j - i) > 14), track[0])
            room, clock, h, phones, game = self.play(track=track)
            self.race(room, clock, game.players)
            times = [row['time'] for row in game.rows]
            self.assertTrue(all(times), (track[0], game.rows))
            self.assertTrue(20 < min(times) and max(times) < 60, (track[0], times))

    def test_winner_starts_the_last_call(self):
        room, clock, h, phones, game = self.play()
        self.race(room, clock, [1])
        self.assertEqual(game.rows[0]['id'], 1)
        self.assertEqual(game.rows[0]['points'], 1000)
        self.assertIsNone(game.rows[1]['time'])
        self.assertLess(clock.now(), racer.INTRO + racer.RACE_TIME)
        self.assertTrue(game.winners())

    def test_no_hands_no_points_and_no_flood(self):
        room, clock, h, phones, game = self.play(MANY)
        states = sum(m['t'] == 'state' for m in phones[1].sent)
        for bad in ('x', 5, True, None, [1]):
            send(room, phones[0], t='input', steer=bad)
        self.assertEqual(game.cars[1].steer, 0)
        clock.advance(20)
        self.assertEqual(sum(m['t'] == 'state' for m in phones[1].sent), states)
        for car in game.cars.values():
            self.assertTrue(0 <= car.x <= racer.WIDTH and 0 <= car.y <= racer.HEIGHT)
        clock.advance(400)
        self.assertEqual(room.phase, 'results')

    def test_race_ends_when_everybody_left(self):
        room, clock, h, phones, game = self.play()
        for conn in phones:
            room.disconnect(conn)
        clock.advance(1)
        self.assertEqual(game.step, 'reveal')


class PinTest(unittest.TestCase):
    def test_content(self):
        items = load('pindrop')
        self.assertGreaterEqual(len(items), 50)
        for item in items:
            self.assertTrue(all(item[k][lang] for k in ('name', 'where') for lang in ('en', 'pl')))
            self.assertTrue(pindrop.valid(item['at']) and -58 < item['at'][1] < 84, item)
        self.assertEqual(len({i['name']['en'] for i in items}), len(items))

    def test_distance_and_points(self):
        warsaw, sydney = (21.01, 52.23), (151.21, -33.87)
        self.assertAlmostEqual(pindrop.distance(warsaw, sydney), 15600, delta=150)
        self.assertAlmostEqual(pindrop.distance((179, 0), (-179, 0)), 222, delta=3)      # across the date line
        self.assertEqual(pindrop.points_for(50), 1000)
        self.assertGreater(pindrop.points_for(500), pindrop.points_for(5000))

    def test_round(self):
        room, clock, h, (a, b, c) = start('pindrop')
        game = room.game
        lon, lat = game.q['at']
        self.assertNotIn('at', a.last()['game'])
        self.assertNotIn('at', h.last()['game'])
        for bad in ([1], 'x', [999, 0], [True, 1], None):
            send(room, a, t='input', pin=bad, lock=True)
        self.assertEqual(game.locked, set())
        send(room, a, t='input', pin=[lon, lat])
        send(room, a, t='input', lock=True)
        send(room, a, t='input', pin=[0, 0])                      # locked: ignored
        self.assertTrue(a.last()['game']['locked'])
        send(room, b, t='input', pin=[-lon, -lat])                # never locks in, still counts
        clock.advance(pindrop.ANSWER_TIME)
        self.assertEqual(game.step, 'reveal')
        self.assertEqual([r['id'] for r in game.rows], [1, 2, 3])
        self.assertEqual(game.score[1], 1000)
        self.assertIsNone(c.last()['game']['mine']['km'])
        self.assertEqual(h.last()['game']['at'], [lon, lat])

    def test_everyone_locked_reveals_at_once(self):
        room, clock, h, phones = start('pindrop')
        for conn in phones:
            send(room, conn, t='input', pin=[10, 10], lock=True)
        self.assertEqual(room.game.step, 'reveal')
        self.assertEqual({r['place'] for r in room.game.rows}, {1})


if __name__ == '__main__':
    unittest.main()
