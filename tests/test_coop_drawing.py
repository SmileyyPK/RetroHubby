import random
import unittest

from retrohubby.content import load
from retrohubby.games.panic import (COOLDOWN, INTRO, MAX_STRIKES, ROOM_TIME, STRIKE_PENALTY, make_room_puzzle,
                                    rule_text, solve, target)
from retrohubby.games.sketch import FINISH, GUESS, matches, normal, steps_for
from tests.helpers import send
from tests.test_party_games import start

PNG = 'data:image/png;base64,iVBORw0KGgo='


class PanicLogicTest(unittest.TestCase):
    def test_first_applicable_rule_wins(self):
        panel = {'light': 'red', 'code': 427,
                 'buttons': [{'color': 'blue', 'number': 3}, {'color': 'red', 'number': 8}, {'color': 'red', 'number': 1}]}
        rules = [(('light', 'green'), ('position', 1)),        # condition false
                 (('odd',), ('first', 'yellow')),              # true, but no yellow button
                 (('has', 2), ('last', 'red')),                # applies: rightmost red = C
                 (('always',), ('highest',))]
        self.assertEqual(solve(rules, panel), (2, 3))
        self.assertEqual(target(('digit',), panel), None)     # last digit 7 > 3 buttons
        self.assertEqual(target(('highest',), panel), 1)
        self.assertEqual(target(('number', 1), panel), 2)

    def test_generated_puzzles_are_solvable_and_translated(self):
        rng = random.Random(5)
        for _ in range(200):
            panel, rules, answer, n = make_room_puzzle(rng, 6)
            self.assertEqual(solve(rules, panel), (answer, n))
            self.assertEqual(rules[-1][0], ('always',))
            for rule in rules:
                text = rule_text(rule)
                self.assertTrue(text['en'] and text['pl'])
                self.assertNotIn('%', text['en'] + text['pl'])

    def test_rules_split_across_phones(self):
        room, clock, h, phones = start('panic')
        game = room.game
        mine = [[r['n'] for r in p.last()['game']['rules']] for p in phones]
        self.assertEqual(sorted(sum(mine, [])), list(range(1, len(game.rules) + 1)))
        self.assertTrue(all(mine))
        self.assertNotIn('answer', phones[0].last()['game'])
        self.assertIsInstance(h.last()['game']['rules'], int)   # the big screen only counts them

    def test_strikes_cooldown_and_opening(self):
        room, clock, h, (a, b, c) = start('panic')
        game = room.game
        clock.advance(INTRO)
        self.assertEqual(game.step, 'play')
        wrong = next(i for i in range(len(game.panel['buttons'])) if i != game.answer)
        before = game.ends_in()
        send(room, a, t='input', press=wrong)
        self.assertEqual(game.strikes, 1)
        self.assertAlmostEqual(game.ends_in(), before - STRIKE_PENALTY, places=1)
        send(room, a, t='input', press=game.answer)            # still cooling down: ignored
        self.assertEqual(game.step, 'play')
        self.assertGreater(a.last()['game']['cool'], 0)
        clock.advance(COOLDOWN)
        send(room, b, t='input', press=game.answer)
        self.assertEqual(game.step, 'reveal')
        self.assertEqual(game.result, 'open')
        self.assertEqual(len(set(game.score.values())), 1)       # co-op: same points for all
        self.assertGreater(game.score[1], 0)

    def test_three_strikes_or_timeout_lock_the_room(self):
        room, clock, h, phones = start('panic')
        game = room.game
        clock.advance(INTRO)
        wrong = [i for i in range(len(game.panel['buttons'])) if i != game.answer]
        for k in range(MAX_STRIKES):
            send(room, phones[k], t='input', press=wrong[k % len(wrong)])
        self.assertEqual(game.result, 'locked')
        clock.advance(10)
        clock.advance(INTRO + ROOM_TIME + 1)
        self.assertEqual(game.round, 1)
        self.assertEqual(game.result, 'locked')

    def test_full_game_ends(self):
        room, clock, *_ = start('panic')
        clock.advance(500)
        self.assertEqual(room.phase, 'results')


class SketchTest(unittest.TestCase):
    def test_content(self):
        items = load('sketch')
        self.assertGreaterEqual(len(items), 40)
        self.assertTrue(all(i['en'] and i['pl'] for i in items))

    def test_matching(self):
        prompt = {'en': 'cat on a skateboard', 'pl': 'kot na deskorolce'}
        self.assertTrue(matches('A cat on the skateboard!', prompt))
        self.assertTrue(matches('KOT NA DESKOROLCE', prompt))
        self.assertTrue(matches('cat on skateboard dude', prompt))
        self.assertFalse(matches('dog', prompt))
        self.assertFalse(matches('', prompt))
        self.assertEqual(normal('Żółć łódź'), 'zolc lodz')

    def test_steps(self):
        self.assertEqual([steps_for(n) for n in range(3, 9)], [2, 4, 4, 6, 6, 6])

    def test_relay_passes_chains_and_scores(self):
        room, clock, h, phones = start('sketch', names=('Ala', 'Bob', 'Cid', 'Dan'))
        game = room.game
        by_id = {i + 1: p for i, p in enumerate(phones)}
        self.assertEqual(game.steps, 4)
        # step 1: everyone draws their own prompt
        for pid, conn in by_id.items():
            task = conn.last()['game']['task']
            self.assertIn('prompt', task)
            send(room, conn, t='input', image='javascript:x')        # rejected
            send(room, conn, t='input', image=PNG)
        self.assertEqual(game.step, 'guess')
        # step 2: guess the previous player's drawing; first player's guess is right
        for pid, conn in by_id.items():
            task = conn.last()['game']['task']
            self.assertEqual(task['image'], PNG)
            chain = game.chains[game.chain_of(pid)]
            self.assertNotEqual(chain['owner'], pid)
            text = chain['prompt']['en'] if pid == game.order[0] else 'no idea'
            send(room, conn, t='input', text=text)
        self.assertEqual(game.step, 'draw')
        # step 3: draw the guess; step 4: guess again (let it time out for one player)
        for conn in phones:
            self.assertIn('text', conn.last()['game']['task'])
            send(room, conn, t='input', image=PNG)
        for conn in phones[:-1]:
            send(room, conn, t='input', text='something')
        self.assertEqual(game.step, 'guess')
        clock.advance(30)
        self.assertEqual(game.step, 'show')
        self.assertEqual(h.last()['game']['chain_no'], 1)
        self.assertTrue(all(len(c['items']) == 4 for c in game.chains))
        self.assertEqual(sum(game.score.values()), 2 * GUESS)
        clock.advance(200)
        self.assertEqual(room.phase, 'results')

    def test_finish_bonus(self):
        room, clock, h, phones = start('sketch')
        game = room.game
        for conn in phones:
            send(room, conn, t='input', image=PNG)
        for pid in list(game.order):
            chain = game.chains[game.chain_of(pid)]
            send(room, phones[pid - 1], t='input', text=chain['prompt']['pl'])
        self.assertEqual(game.step, 'show')
        # every chain: guesser + drawer get GUESS, all three in the chain get FINISH
        for pid in game.players:
            self.assertEqual(game.score[pid], 2 * GUESS + 2 * FINISH)


if __name__ == '__main__':
    unittest.main()
