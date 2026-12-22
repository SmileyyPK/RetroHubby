import math
import unittest

from retrohubby.games.brush import (COLOR, DIRECTIONS, DONE, HOLD_EXPIRES, INTRO, PAINT_TIME, REVEAL, SHAPES, SPEED,
                                    deal, sample, split_at)
from tests.helpers import join, send
from tests.test_party_games import start

SIX = ('Ala', 'Bob', 'Cid', 'Dan', 'Eva', 'Fay')


def steer(game, phones, skip=()):
    """What a perfect team would press now: towards the next unpainted bit of the line."""
    todo = next((i for i, done in enumerate(game.painted) if not done), None)
    if todo is None:
        return set(), 0
    x, y, color = game.line[todo]
    want = set()
    if abs(x - game.x) > .6:
        want.add('right' if x > game.x else 'left')
    if abs(y - game.y) > .6:
        want.add('down' if y > game.y else 'up')
    return want, color


def autopilot(room, clock, phones, seconds=PAINT_TIME + 1):
    game, rnd = room.game, room.game.round
    end = clock.now() + seconds
    while game.step == 'play' and game.round == rnd and clock.now() < end:
        want, color = steer(game, phones)
        for pid, jobs in game.holders().items():
            conn = room.players[pid].conn
            if COLOR in jobs and color != game.color:
                send(room, conn, t='input', swap=True)
            send(room, conn, t='input', hold=[d for d in jobs if d in want])
        clock.advance(.04)


class ShapesTest(unittest.TestCase):
    def test_shapes_fit_the_canvas_and_the_time(self):
        for _, en, pl, points in SHAPES:
            self.assertTrue(en and pl)
            self.assertTrue(all(10 <= v <= 90 for p in points for v in p), en)
            length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
            self.assertLess(length / SPEED, PAINT_TIME / 2, en)      # room for mistakes
            split = split_at(points)
            colors = [c for *_, c in sample(points, split)]
            self.assertTrue(.25 < sum(colors) / len(colors) < .75, en)

    def test_enough_shapes_for_the_longest_game(self):
        for level in (1, 2, 3):
            self.assertGreaterEqual(sum(s[0] == level for s in SHAPES), 3)

    def test_every_direction_has_a_holder_and_everyone_a_job(self):
        for n in range(2, 17):
            for turn in range(n):
                jobs = deal(list(range(n)), turn)
                self.assertTrue(all(jobs.values()), n)
                held = sum(jobs.values(), [])
                self.assertTrue(set(DIRECTIONS) <= set(held), n)
                self.assertEqual(held.count(COLOR), 1 if n >= 5 else 0)
        self.assertNotEqual(deal([1, 2, 3, 4], 0), deal([1, 2, 3, 4], 1))
        for jobs in deal([1, 2], 0).values():      # two players: one vertical, one horizontal each
            self.assertEqual(len({'up', 'down'} & set(jobs)), 1)


class BrushTest(unittest.TestCase):
    def play(self, names=('Ala', 'Bob', 'Cid')):
        room, clock, h, phones = start('brush', names=names)
        clock.advance(INTRO)
        self.assertEqual(room.game.step, 'play')
        return room, clock, h, phones, room.game

    def holder(self, room, job):
        pid = next(pid for pid, jobs in room.game.holders().items() if job in jobs)
        return pid, room.players[pid].conn

    def test_hold_moves_only_own_direction_and_does_not_flood_phones(self):
        room, clock, h, phones, game = self.play()
        x, y = game.x, game.y
        pid, conn = self.holder(room, 'right')
        other = next(d for d in DIRECTIONS if d not in game.holders()[pid])
        counts = [len(p.sent) for p in phones]
        send(room, conn, t='input', hold=['right', other, 7])
        clock.advance(.4)
        self.assertAlmostEqual(game.x - x, SPEED * .4, delta=1.5)
        self.assertEqual(game.y, y)
        self.assertEqual([len(p.sent) for p in phones], counts)       # only the big screen gets frames
        frame = h.last('frame')
        self.assertEqual(frame['lit'], ['right'])
        send(room, conn, t='input', hold=[])
        x = game.x
        clock.advance(.4)
        self.assertEqual(game.x, x)

    def test_silent_phone_lets_go(self):
        room, clock, h, phones, game = self.play()
        _, conn = self.holder(room, 'right')
        send(room, conn, t='input', hold=['right'])
        clock.advance(HOLD_EXPIRES + .1)
        x = game.x
        clock.advance(1)
        self.assertEqual(game.x, x)

    def test_lost_player_hands_the_direction_over_and_gets_it_back(self):
        room, clock, h, phones, game = self.play()
        pid, conn = self.holder(room, 'up')
        token = room.players[pid].token
        room.disconnect(conn)
        new, _ = self.holder(room, 'up')
        self.assertNotEqual(new, pid)
        self.assertIn('up', room.players[new].conn.last()['game']['jobs'])
        join(room, room.players[pid].name, token)
        self.assertEqual(self.holder(room, 'up')[0], pid)

    def test_shared_direction_is_strongest_together(self):
        room, clock, h, phones, game = self.play(tuple('P%d' % i for i in range(9)))
        team = [pid for pid, jobs in game.holders().items() if 'up' in jobs]
        self.assertEqual(len(team), 2)
        send(room, room.players[team[0]].conn, t='input', hold=['up'])
        alone = game.forces(clock.now())[0]['up']
        send(room, room.players[team[1]].conn, t='input', hold=['up'])
        self.assertLess(alone, 1)
        self.assertEqual(game.forces(clock.now())[0]['up'], 1)

    def test_good_team_finishes_early_with_three_stars(self):
        for names in (('Ala', 'Bob'), SIX):
            room, clock, h, phones, game = self.play(names)
            autopilot(room, clock, phones)
            self.assertEqual(game.step, 'reveal')
            self.assertGreaterEqual(game.cover(), DONE)
            self.assertEqual(game.result['stars'], 3, game.result)
            self.assertGreater(game.result['left'], 0)
            self.assertEqual(len(set(game.score.values())), 1)
            self.assertGreater(game.score[1], 880)
            self.assertEqual(h.last()['game']['result'], game.result)
            self.assertTrue(game.winners())

    def test_wrong_colour_paints_nothing(self):
        room, clock, h, phones, game = self.play(SIX)
        before = sum(game.painted)
        _, conn = self.holder(room, COLOR)
        stranger = next(p.conn for p in room.players.values() if p.conn is not conn)
        send(room, stranger, t='input', swap=True)
        self.assertEqual(game.color, 0)
        send(room, conn, t='input', swap=True)
        self.assertEqual(game.color, 1)
        dx = [d for d in steer(game, phones)[0]][0]
        send(room, self.holder(room, dx)[1], t='input', hold=[dx])
        clock.advance(.5)
        self.assertEqual(sum(game.painted), before)
        self.assertLess(game.neat(), .5)

    def test_idle_game_ends_with_almost_nothing(self):
        room, clock, h, phones, game = self.play()
        clock.advance(PAINT_TIME + .1)
        self.assertEqual(game.step, 'reveal')
        self.assertEqual(game.result['stars'], 0)
        clock.advance(REVEAL)
        self.assertEqual(game.round, 1)
        clock.advance(400)
        self.assertEqual(room.phase, 'results')

    def test_stopping_the_game_stops_the_brush(self):
        room, clock, h, phones, game = self.play()
        room.to_lobby()
        n = len(h.sent)
        clock.advance(5)
        self.assertEqual(len(h.sent), n)


if __name__ == '__main__':
    unittest.main()
