"""Awards: titles at the end of a game or a marathon, from what the games counted."""
import unittest

from retrohubby.games import GAMES
from retrohubby.games.base import Game
from retrohubby.room import BETWEEN
from tests.helpers import send
from tests.test_marathon import ready_room, run_out
from tests.test_party_games import start


class FakeRoom:
    players = {1: None, 2: None, 3: None}


class NoteTest(unittest.TestCase):
    def game(self):
        g = Game(FakeRoom(), [1, 2, 3], 3)
        g.awards = (('fast', 'time', 'low'), ('busy', 'count', 'high'), ('none', 'missing', 'high'))
        return g

    def test_sum_max_min_and_ties(self):
        g = self.game()
        g.note('count', 1)
        g.note('count', 1)
        g.note('count', 2, 2)
        for pid, v in ((1, 300), (1, 250), (2, 250), (3, 400)):
            g.note('time', pid, v, 'min')
        g.note('best', 3, 5, 'max')
        g.note('best', 3, 2, 'max')
        self.assertEqual(g.stats['best'][3], 5)
        won = {a['key']: a for a in g.winners()}
        self.assertEqual(won['fast']['ids'], [1, 2])          # a tie shares the award
        self.assertEqual(won['fast']['value'], 250)
        self.assertEqual(won['busy']['ids'], [1, 2])
        self.assertNotIn('none', won)

    def test_nothing_positive_means_no_award(self):
        g = self.game()
        g.note('count', 1, 0)
        self.assertEqual([a['key'] for a in g.winners()], [])

    def test_every_game_names_its_awards(self):
        for game in GAMES.values():
            self.assertTrue(game.awards, game.id)


class GameAwardsTest(unittest.TestCase):
    def test_ballpark_closest_and_results(self):
        room, clock, h, phones = start('ballpark', rounds=3)
        while room.phase == 'game':
            if room.game.step == 'answer':
                answer = room.game.q['a']
                for i, conn in enumerate(phones):
                    send(room, conn, t='input', value=answer + i * 100 + 1)
            clock.advance(1)
        awards = h.last()['awards']
        self.assertEqual(awards[0]['key'], 'bullseye')
        self.assertEqual(awards[0]['ids'], [1])
        self.assertEqual(awards[0]['value'], 3)
        self.assertEqual(phones[0].last()['awards'][0]['key'], 'bullseye')
        self.assertEqual(phones[1].last()['awards'], [])
        send(room, h, t='lobby')
        self.assertEqual(h.last()['awards'], [])

    def test_who_said_it_detective_and_mystery(self):
        room, clock, h, phones = start('whosaid', rounds=3)
        ids = [c.last('welcome')['id'] for c in phones]
        while room.phase == 'game':
            g = room.game
            if g.step == 'write':
                for i, conn in enumerate(phones):
                    send(room, conn, t='input', text='answer %d' % i)
            elif g.step == 'guess':
                for pid, conn in zip(ids, phones):
                    if pid != g.author:
                        # Ala always guesses right; the others always pick someone else.
                        wrong = next(x for x in ids if x not in (pid, g.author))
                        send(room, conn, t='input', choice=g.author if pid == ids[0] else wrong)
            clock.advance(1)
        won = {a['key']: a for a in h.last()['awards']}
        self.assertEqual(won['detective']['ids'], [ids[0]])
        self.assertIn('mystery', won)

    def test_marathon_keeps_one_title_per_game(self):
        room, clock, h, phones = ready_room(['Ala', 'Bob'])
        send(room, h, t='start', game='marathon', games=['reflex', 'ballpark'])
        room.game.note('reaction', 1, 200, 'min')
        room.game.note('mash', 2, 40, 'max')
        run_out(room, clock, 'between')
        clock.advance(BETWEEN)
        room.game.note('closest', 2)
        run_out(room, clock, 'results')
        self.assertEqual([(a['game'], a['key']) for a in h.last()['awards']],
                         [('reflex', 'fastest'), ('ballpark', 'bullseye')])


if __name__ == '__main__':
    unittest.main()
