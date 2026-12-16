import unittest

from retrohubby.content import load
from retrohubby.games import auction, oddone, zoom
from tests.helpers import send
from tests.test_party_games import start

JPEG = 'data:image/jpeg;base64,/9j/4AAQSkZJRg=='


class OddOneOutTest(unittest.TestCase):
    def test_content(self):
        pairs = load('oddone')
        self.assertGreaterEqual(len(pairs), 30)
        for pair in pairs:
            for side in ('q', 'odd'):
                self.assertTrue(pair[side]['en'] and pair[side]['pl'])
            self.assertNotEqual(pair['q']['en'], pair['odd']['en'])

    def test_round(self):
        room, clock, h, phones = start('oddone', names=('Ala', 'Bob', 'Cid', 'Dan'))
        game = room.game
        odd = game.odd
        conn = {i + 1: c for i, c in enumerate(phones)}
        questions = {pid: c.last()['game']['question']['en'] for pid, c in conn.items()}
        self.assertEqual(questions[odd], game.pair['odd']['en'])
        self.assertEqual(len({q for pid, q in questions.items() if pid != odd}), 1)
        self.assertNotIn('odd', phones[0].last()['game'])                 # nobody learns who it is
        for pid, c in conn.items():
            send(room, c, t='input', text='answer %d' % pid)
        self.assertEqual(game.step, 'vote')
        self.assertEqual(h.last()['game']['question'], game.pair['q'])
        self.assertNotIn('odd', h.last()['game'])
        others = [pid for pid in conn if pid != odd]
        send(room, conn[odd], t='input', choice=others[0])               # the odd one cannot vote
        self.assertNotIn(odd, game.votes)
        send(room, conn[others[0]], t='input', choice=others[0])         # nor for themselves
        self.assertNotIn(others[0], game.votes)
        send(room, conn[others[0]], t='input', choice=odd)
        send(room, conn[others[1]], t='input', choice=odd)
        send(room, conn[others[2]], t='input', choice=others[0])
        self.assertEqual(game.step, 'reveal')
        self.assertEqual(game.score[others[0]], oddone.FOUND)
        self.assertEqual(game.score[others[2]], 0)
        self.assertEqual(game.score[odd], oddone.HIDDEN)                   # fooled one, most voted
        self.assertEqual(h.last()['game']['odd'], odd)
        clock.advance(500)
        self.assertEqual(room.phase, 'results')

    def test_everyone_is_odd_once_before_twice(self):
        room, clock, h, phones = start('oddone', rounds=5)
        seen = []
        for _ in range(3):
            seen.append(room.game.odd)
            clock.advance(oddone.ANSWER_TIME)                            # no answers: next round
        self.assertEqual(sorted(seen), [1, 2, 3])


class JunkAuctionTest(unittest.TestCase):
    def test_content(self):
        items = load('auction')
        self.assertGreaterEqual(len(items), 30)
        self.assertTrue(all(i['name']['en'] and i['name']['pl'] and 0 <= i['low'] < i['high'] for i in items))

    def test_bidding_fee_and_score(self):
        room, clock, h, (a, b, c) = start('auction')
        game = room.game
        appraiser = game.appraiser
        phones = {1: a, 2: b, 3: c}
        self.assertEqual(phones[appraiser].last()['game']['secret'], game.value)
        other = next(pid for pid in phones if pid != appraiser)
        self.assertNotIn('secret', phones[other].last()['game'])
        self.assertNotIn('value', h.last()['game'])
        send(room, phones[other], t='input', **{'raise': 50})            # too early: still the intro
        self.assertEqual(game.bid, 0)
        clock.advance(auction.INTRO)
        send(room, phones[other], t='input', **{'raise': 50})
        send(room, phones[other], t='input', **{'raise': 50})            # cannot outbid yourself
        self.assertEqual((game.bid, game.leader), (50, other))
        send(room, phones[appraiser], t='input', **{'raise': 7})         # not an allowed step
        send(room, phones[appraiser], t='input', **{'raise': 100})
        send(room, phones[other], t='input', **{'raise': 100})
        self.assertEqual((game.bid, game.leader), (250, other))
        clock.advance(auction.MIN_TIME - 1)
        send(room, phones[appraiser], t='input', **{'raise': 10})        # a late raise extends the auction
        self.assertEqual(game.step, 'bid')
        clock.advance(auction.EXTEND - .5)
        self.assertEqual(game.step, 'bid')
        send(room, phones[other], t='input', **{'raise': 10})
        clock.advance(auction.EXTEND)
        self.assertEqual(game.step, 'reveal')
        self.assertEqual(game.coins[other], auction.START_COINS - 270)
        self.assertEqual(game.won[other], game.value)
        self.assertEqual(game.coins[appraiser], auction.START_COINS + 54)
        self.assertEqual(game.score[other], auction.START_COINS - 270 + game.value)
        clock.advance(1000)
        self.assertEqual(room.phase, 'results')

    def test_cannot_bid_more_than_you_have(self):
        room, clock, h, (a, b, c) = start('auction')
        game = room.game
        clock.advance(auction.INTRO)
        game.coins[1] = 40
        send(room, a, t='input', **{'raise': 50})
        self.assertIsNone(game.leader)


class ZoomOutTest(unittest.TestCase):
    def test_round(self):
        room, clock, h, phones = start('zoom')
        game = room.game
        shooter = game.photographer
        conn = {i + 1: p for i, p in enumerate(phones)}
        guessers = [pid for pid in conn if pid != shooter]
        send(room, conn[guessers[0]], t='input', image=JPEG, label='mug')          # not the photographer
        send(room, conn[shooter], t='input', image='data:text/html;base64,x', label='mug')
        send(room, conn[shooter], t='input', image=JPEG, label='')
        self.assertEqual(game.step, 'shoot')
        send(room, conn[shooter], t='input', image=JPEG, label='Coffee mug')
        self.assertEqual(game.step, 'zoom')
        self.assertEqual(h.last()['game']['image'], JPEG)
        self.assertNotIn('image', conn[guessers[0]].last()['game'])               # phones never get it
        self.assertNotIn('label', conn[guessers[0]].last()['game'])
        send(room, conn[guessers[0]], t='input', text='cup')
        self.assertNotIn(guessers[0], game.right)
        send(room, conn[guessers[0]], t='input', text='coffee mug')              # cooling down
        self.assertNotIn(guessers[0], game.right)
        clock.advance(zoom.COOLDOWN)
        send(room, conn[guessers[0]], t='input', text='a coffee mug')
        clock.advance(10)
        send(room, conn[guessers[1]], t='input', text='COFFEE MUG!')
        self.assertEqual(game.step, 'reveal')                                    # everyone got it
        first, second = game.right[guessers[0]], game.right[guessers[1]]
        self.assertGreater(first, second)
        self.assertEqual(game.score[shooter], 2 * zoom.PER_GUESSER)
        self.assertEqual(h.last()['game']['label'], 'Coffee mug')
        clock.advance(zoom.REVEAL)
        self.assertNotEqual(game.photographer, shooter)

    def test_no_photo_moves_on_and_game_ends(self):
        room, clock, h, phones = start('zoom')
        clock.advance(zoom.SHOOT_TIME * 5)
        self.assertEqual(room.phase, 'results')


if __name__ == '__main__':
    unittest.main()
