import unittest

from retrohubby.content import load
from retrohubby.games import retrollion as rl
from tests.helpers import send
from tests.test_party_games import start


class ContentTest(unittest.TestCase):
    def test_every_category_is_rich_and_bilingual(self):
        cats = load('retrollion')
        self.assertGreaterEqual(len(cats), 21)                 # three full games without repeats
        for cat in cats:
            self.assertTrue(cat['q']['en'] and cat['q']['pl'])
            tiers = [a[2] for a in cat['answers']]
            self.assertGreaterEqual(len(tiers), 30, cat['q']['en'])
            self.assertEqual(set(tiers), set(range(6)), cat['q']['en'])   # every rarity exists
            self.assertTrue(all(a[0] and a[1] for a in cat['answers']))

    def test_matching(self):
        cat = next(c for c in load('retrollion') if c['q']['en'] == 'Name a sea animal')
        name = lambda i: cat['answers'][i][0]
        self.assertEqual(name(rl.find(cat, 'The Shark')), 'shark')
        self.assertEqual(name(rl.find(cat, 'OŚMIORNICA')), 'octopus')
        self.assertEqual(name(rl.find(cat, 'killer whale')), 'orca/killer whale')
        self.assertEqual(name(rl.find(cat, 'dolphins')), 'dolphin')
        self.assertIsNone(rl.find(cat, 'pizza'))


class GameTest(unittest.TestCase):
    def test_rarity_shared_answers_and_depth(self):
        room, clock, h, (a, b, c) = start('retrollion')
        game = room.game
        self.assertEqual(game.rounds, 7)
        cat = game.category
        by_tier = {}
        for en, pl, tier in cat['answers']:
            by_tier.setdefault(tier, en.split('/')[0])
        send(room, a, t='input', text='definitely not an answer')
        self.assertEqual(a.last()['game']['refused'], 'definitely not an answer')
        send(room, a, t='input', text=by_tier[5])
        send(room, a, t='input', text=by_tier[0])                # locked: the first accepted counts
        send(room, b, t='input', text=by_tier[3])
        send(room, c, t='input', text=by_tier[3])                # same as Bob: both drop to Uncommon
        self.assertEqual(game.step, 'reveal')
        self.assertEqual(game.score[1], 100 * rl.METRES)
        self.assertEqual(game.score[2], 30 * rl.METRES)
        self.assertTrue(game.results[3]['shared'])
        view = h.last()['game']
        self.assertEqual(view['results']['1']['tier'], 5)
        self.assertEqual(a.last()['game']['result']['metres'], 1000)
        self.assertNotIn(cat['answers'][game.picked[1]][0].split('/')[0], [m['en'] for m in view['missed']])

    def test_timeout_and_full_game(self):
        room, clock, h, phones = start('retrollion')
        clock.advance(rl.ANSWER_TIME)
        self.assertEqual(room.game.step, 'reveal')
        self.assertEqual(room.game.results, {})
        clock.advance(1000)
        self.assertEqual(room.phase, 'results')


if __name__ == '__main__':
    unittest.main()
