import tempfile
import unittest
from pathlib import Path

from retrohubby.content import FOLDER, Deck, load
from retrohubby.games import GAMES
from retrohubby.games.ballpark import ANSWER_TIME, BET_POINTS, REVEAL as BP_REVEAL, number
from retrohubby.games.whosaid import CORRECT, FOOLED, PROMPTS, REVEAL as WS_REVEAL, clean_text
from tests.helpers import host, join, make_room, send


class ContentTest(unittest.TestCase):
    def test_every_item_in_both_languages(self):
        for q in load('ballpark'):
            self.assertTrue(q['q']['en'] and q['q']['pl'], q)
            self.assertEqual(set(q['unit']), {'en', 'pl'})
            self.assertIsInstance(q['a'], (int, float))
        for p in load('whosaid'):
            self.assertTrue(p['en'] and p['pl'], p)
        self.assertGreaterEqual(len(load('ballpark')), 30)
        self.assertGreaterEqual(len(load('whosaid')), 30)

    def test_answers_are_not_in_the_public_web_folder(self):
        web = FOLDER.parent / 'web'
        self.assertFalse(list(web.rglob('ballpark*.json')))

    def test_deck_has_no_repeats_until_empty(self):
        import random
        deck = Deck(list(range(10)), random.Random(3))
        self.assertEqual(sorted(deck.draw(4) + deck.draw(6)), list(range(10)))
        self.assertEqual(len(deck.draw(3)), 3)

    def test_next_evening_skips_what_was_played(self):
        import random
        from retrohubby.content import Seen
        path = Path(tempfile.mkdtemp()) / 'seen.json'
        items = [{'q': i} for i in range(10)]
        first = Deck(items, random.Random(1), Seen(path), 'quiz').draw(6)
        second = Deck(items, random.Random(1), Seen(path), 'quiz').draw(4)   # app restarted
        self.assertEqual(sorted(i['q'] for i in first + second), list(range(10)))
        # Everything played: the next evening starts over with the whole deck.
        third = Deck(items, random.Random(2), Seen(path), 'quiz').draw(10)
        self.assertEqual(sorted(i['q'] for i in third), list(range(10)))
        self.assertEqual(len(Seen(path).get('quiz')), 10)
        # A damaged file is ignored.
        path.write_text('{nope', 'utf-8')
        self.assertEqual(Seen(path).get('quiz'), set())

    def test_room_remembers_played_questions_in_the_settings_folder(self):
        tmp = Path(tempfile.mkdtemp())
        room, _ = make_room(tmp)
        drawn = room.deck('ballpark').draw(5)
        again, _ = make_room(tmp)
        later = again.deck('ballpark').draw(len(load('ballpark')) - 5)
        self.assertFalse({q['q']['en'] for q in drawn} & {q['q']['en'] for q in later})

    def test_lobby_lists_games(self):
        room, _ = make_room(Path(tempfile.mkdtemp()))
        games = host(room).last()['games']
        self.assertEqual([g['id'] for g in games], list(GAMES))
        self.assertEqual(next(g for g in games if g['id'] == 'whosaid')['min'], 3)


def start(game_id, names=('Ala', 'Bob', 'Cid'), rounds=3):
    room, clock = make_room(Path(tempfile.mkdtemp()), rounds=rounds)
    h = host(room)
    phones = [join(room, n) for n in names]
    for conn in phones:
        send(room, conn, t='ready', value=True)
    send(room, h, t='start', game=game_id)
    return room, clock, h, phones


class BallparkTest(unittest.TestCase):
    def test_number_validation(self):
        self.assertEqual(number(5.0), 5)
        self.assertEqual(number(2.5), 2.5)
        for bad in (True, '7', None, float('inf'), float('nan'), 1e13):
            self.assertIsNone(number(bad))

    def test_round_with_bets(self):
        room, clock, h, (a, b, c) = start('ballpark')
        game = room.game
        answer = game.q['a']
        self.assertNotIn('answer', a.last()['game'])        # never sent early
        self.assertNotIn('answer', h.last()['game'])
        send(room, a, t='input', value=answer + 1)
        send(room, b, t='input', value=answer + 100)
        send(room, b, t='input', value=answer)               # second answer ignored
        send(room, c, t='input', value=answer + 1)            # same guess as Ala
        self.assertEqual(game.step, 'bet')
        options = a.last()['game']['options']
        self.assertEqual([o['value'] for o in options], [answer + 1, answer + 100])
        self.assertEqual(options[0]['names'], ['Ala', 'Cid'])
        send(room, a, t='input', choice=0)
        send(room, b, t='input', choice=0)
        send(room, c, t='input', choice=7)                    # invalid: ignored
        self.assertEqual(game.step, 'bet')
        send(room, c, t='input', choice=1)
        self.assertEqual(game.step, 'reveal')
        self.assertEqual(a.last()['game']['answer'], answer)
        self.assertEqual(game.score, {1: 1000 + BET_POINTS, 2: 650 + BET_POINTS, 3: 1000})
        clock.advance(BP_REVEAL)
        self.assertEqual(game.round, 1)
        self.assertEqual(game.step, 'answer')

    def test_timeouts_and_single_guess_skip_bets(self):
        room, clock, h, (a, b, c) = start('ballpark')
        send(room, a, t='input', value=10)
        clock.advance(ANSWER_TIME)
        self.assertEqual(room.game.step, 'reveal')   # one distinct guess: nothing to bet on
        self.assertEqual(room.game.score[1], 1000)
        self.assertEqual(room.game.score[2], 0)

    def test_full_game_ends(self):
        room, clock, *_ = start('ballpark')
        clock.advance(200)
        self.assertEqual(room.phase, 'results')
        self.assertEqual(len(room.final), 3)


class WhoSaidItTest(unittest.TestCase):
    def test_needs_three_players(self):
        room, clock, h, phones = start('whosaid', names=('Ala', 'Bob'))
        self.assertEqual(room.phase, 'lobby')

    def test_prompt_count_scales(self):
        for setting, prompts in PROMPTS.items():
            room, *_ = start('whosaid', rounds=setting)
            self.assertEqual(len(room.game.prompts), prompts)

    def test_clean_text(self):
        self.assertEqual(clean_text('  pizza\n\tevery   day '), 'pizza every day')
        self.assertEqual(len(clean_text('x' * 200)), 80)
        self.assertEqual(clean_text(5), '')

    def test_guessing_and_points(self):
        room, clock, h, (a, b, c) = start('whosaid')
        game = room.game
        self.assertIn('en', a.last()['game']['prompt'])
        send(room, a, t='input', text='Pierogi')
        send(room, b, t='input', text='   ')               # empty: ignored
        send(room, b, t='input', text='Sushi')
        self.assertEqual(game.step, 'write')
        self.assertEqual(h.last()['game']['answered'], [1, 2])
        self.assertNotIn('answer', h.last()['game'])
        send(room, c, t='input', text='Tacos')
        self.assertEqual(game.step, 'guess')
        author = game.author
        texts = {1: 'Pierogi', 2: 'Sushi', 3: 'Tacos'}
        self.assertEqual(h.last()['game']['answer'], texts[author])
        self.assertNotIn('author', h.last()['game'])
        phones = {1: a, 2: b, 3: c}
        others = [p for p in (1, 2, 3) if p != author]
        self.assertTrue(phones[author].last()['game']['is_author'])
        send(room, phones[author], t='input', choice=others[0])   # the author cannot vote
        send(room, phones[others[0]], t='input', choice=others[0])  # nor for themselves
        self.assertEqual(game.votes, {})
        send(room, phones[others[0]], t='input', choice=author)    # right
        send(room, phones[others[1]], t='input', choice=others[0])  # fooled
        self.assertEqual(game.step, 'reveal')
        self.assertEqual(game.score[others[0]], CORRECT)
        self.assertEqual(game.score[author], FOOLED)
        self.assertEqual(h.last()['game']['author'], author)
        clock.advance(WS_REVEAL)
        self.assertEqual(game.step, 'guess')
        self.assertEqual(game.item, 1)

    def test_full_game_ends_even_if_nobody_writes(self):
        room, clock, *_ = start('whosaid')
        clock.advance(500)
        self.assertEqual(room.phase, 'results')


if __name__ == '__main__':
    unittest.main()
