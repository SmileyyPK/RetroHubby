import tempfile
import unittest
from pathlib import Path

from retrohubby.games import GAMES
from retrohubby.room import BETWEEN, COLORS
from retrohubby.settings import Settings
from tests.helpers import host, join, make_room, send


def ready_room(names, rounds=3):
    room, clock = make_room(Path(tempfile.mkdtemp()), rounds=rounds)
    h = host(room)
    phones = [join(room, n) for n in names]
    for conn in phones:
        send(room, conn, t='ready', value=True)
    return room, clock, h, phones


def run_out(room, clock, phase, limit=4000):
    """Let timers run (nobody answers) until the room reaches `phase`."""
    for _ in range(limit):
        if room.phase == phase:
            return
        clock.advance(1)
    raise AssertionError('never reached %s, still %s' % (phase, room.phase))


class LobbySizeTest(unittest.TestCase):
    def test_setting_accepts_only_known_sizes(self):
        s = Settings(Path(tempfile.mkdtemp()) / 's.json')
        self.assertEqual(s['max_players'], 8)
        for bad in (9, 17, '12', True, None):
            s.update({'max_players': bad}, save=False)
            self.assertEqual(s['max_players'], 8)
        s.update({'max_players': 16})
        self.assertEqual(Settings(s.path)['max_players'], 16)

    def test_old_sound_switch_becomes_volume(self):
        s = Settings(Path(tempfile.mkdtemp()) / 's.json')
        s.path.write_text('{"lang": "pl", "sound": false}', 'utf-8')
        self.assertEqual(Settings(s.path)['volume'], 0)
        s.update({'sound': True})
        self.assertEqual(s['volume'], 75)
        s.update({'volume': 25, 'sound': False})          # an explicit volume wins
        self.assertEqual(s['volume'], 25)

    def test_sixteen_players_with_their_own_colours(self):
        room, clock, h, _ = ready_room([])
        send(room, h, t='settings', values={'max_players': 16})
        phones = [join(room, 'P%d' % i) for i in range(16)]
        self.assertEqual(join(room, 'Late').last('error')['code'], 'full')
        self.assertEqual(len({p.color for p in room.players.values()}), 16)
        self.assertEqual(len(COLORS), 16)
        self.assertEqual(h.last()['max'], 16)
        for conn in phones:
            send(room, conn, t='ready', value=True)
        for game_id in GAMES:          # every game starts and finishes with 16 players
            send(room, h, t='start', game=game_id)
            self.assertEqual(room.phase, 'game', game_id)
            run_out(room, clock, 'results')
            self.assertEqual(len(room.final), 16)
            send(room, h, t='lobby')
            for conn in phones:
                send(room, conn, t='ready', value=True)

    def test_big_groups_are_capped(self):
        room, clock, h, phones = ready_room(['P%d' % i for i in range(8)])
        send(room, h, t='settings', values={'max_players': 12})
        phones += [join(room, 'Q%d' % i) for i in range(4)]
        for conn in phones:
            send(room, conn, t='ready', value=True)
        send(room, h, t='start', game='whosaid')
        for i, conn in enumerate(phones):
            send(room, conn, t='input', text='answer %d' % i)
        self.assertEqual(room.game.step, 'guess')
        self.assertEqual(len(room.game.queue), 8)


class MarathonTest(unittest.TestCase):
    def test_every_game_in_a_row_with_one_score(self):
        room, clock, h, phones = ready_room(['Ala', 'Bob', 'Cid'])
        send(room, h, t='start', game='marathon')
        m = h.last()['marathon']
        self.assertEqual(m['queue'], list(GAMES))
        self.assertEqual((m['index'], m['count']), (1, len(GAMES)))
        seen = [room.game.id]
        totals = {pid: 0 for pid in room.players}
        original = room.finish

        def finish(standings):                          # add up what every game reports
            for row in standings:
                totals[row['id']] += row['score']
            original(standings)
        room.finish = finish
        for k in range(1, len(GAMES)):
            for pid in room.game.players:
                room.game.score[pid] += 10 * pid      # some points, different per player
            run_out(room, clock, 'between')
            self.assertIsNone(h.last()['game'])
            self.assertEqual(h.last()['final'], [])             # no results between games
            self.assertEqual(phones[0].last()['phase'], 'between')
            self.assertGreater(h.last()['marathon']['ends_in'], 0)
            send(room, phones[0], t='ready', value=True)       # ignored between games
            clock.advance(BETWEEN)
            self.assertEqual(room.phase, 'game')
            seen.append(room.game.id)
        run_out(room, clock, 'results')
        self.assertTrue(any(totals.values()))
        self.assertEqual(seen, list(GAMES))
        final = {row['id']: row['score'] for row in room.final}
        self.assertEqual(final, totals)
        self.assertEqual(room.final[0]['place'], 1)
        self.assertEqual({p.id: p.evening for p in room.players.values()}, totals)
        send(room, h, t='lobby')
        self.assertIsNone(h.last()['marathon'])

    def test_skips_games_for_bigger_groups_and_can_be_stopped(self):
        room, clock, h, phones = ready_room(['Ala', 'Bob'])
        send(room, h, t='start', game='marathon')
        queue = h.last()['marathon']['queue']
        self.assertTrue(queue and all(GAMES[g].min_players <= 2 for g in queue))
        self.assertNotIn('whosaid', queue)
        run_out(room, clock, 'between')
        send(room, h, t='lobby')
        self.assertEqual(room.phase, 'lobby')
        clock.advance(BETWEEN + 1)
        self.assertEqual(room.phase, 'lobby')                  # the cancelled timer does nothing

    def test_chosen_games_in_the_chosen_order(self):
        room, clock, h, phones = ready_room(['Ala', 'Bob'])
        send(room, h, t='start', game='marathon', games=['ballpark', 'nope', 'whosaid', 'reflex', 'ballpark', 3])
        m = h.last()['marathon']
        self.assertEqual(m['queue'], ['ballpark', 'reflex'])    # unknown, repeated and too-big games dropped
        self.assertEqual(room.game.id, 'ballpark')
        run_out(room, clock, 'between')
        clock.advance(BETWEEN)
        self.assertEqual(room.game.id, 'reflex')
        run_out(room, clock, 'results')
        send(room, h, t='lobby')
        for conn in phones:
            send(room, conn, t='ready', value=True)
        send(room, h, t='start', game='marathon', games=[])          # nothing chosen: every game
        self.assertEqual(h.last()['marathon']['queue'][0], 'reflex')
        send(room, h, t='lobby')
        send(room, h, t='start', game='marathon', games=['whosaid'])  # nothing playable: no marathon
        self.assertEqual(room.phase, 'lobby')

    def test_latecomer_joins_from_the_next_game(self):
        room, clock, h, phones = ready_room(['Ala', 'Bob'])
        send(room, h, t='start', game='marathon', games=['ballpark', 'reflex'])
        late = join(room, 'Cid')
        state = late.last()
        self.assertFalse(state['playing'])
        self.assertEqual(state['watch']['title'], 'Ballpark')
        self.assertEqual((state['watch']['round'], state['watch']['rounds']), (1, 3))
        self.assertFalse(state['marathon']['in'])
        self.assertTrue(phones[0].last()['marathon']['in'])
        send(room, late, t='ready', value=True)
        cid = late.last('welcome')['id']
        self.assertTrue(room.players[cid].ready)
        run_out(room, clock, 'between')
        clock.advance(BETWEEN)
        self.assertEqual(room.game.id, 'reflex')
        self.assertIn(cid, room.game.players)
        self.assertTrue(late.last()['playing'])
        self.assertTrue(late.last()['marathon']['in'])
        room.game.score[cid] += 50
        run_out(room, clock, 'results')
        final = {row['id']: row['score'] for row in room.final}
        self.assertEqual(final[cid], 50)                   # from zero, only the games played

    def test_watcher_who_did_not_ask_stays_out(self):
        room, clock, h, phones = ready_room(['Ala', 'Bob'])
        send(room, h, t='start', game='marathon', games=['ballpark', 'reflex'])
        late = join(room, 'Cid')
        run_out(room, clock, 'between')
        clock.advance(BETWEEN)
        self.assertNotIn(late.last('welcome')['id'], room.game.players)
        send(room, h, t='lobby')
        send(room, h, t='start', game='reflex')
        send(room, late, t='ready', value=True)     # a single game: ready only counts in the lobby
        self.assertFalse(room.players[late.last('welcome')['id']].ready)

    def test_ends_early_when_players_leave(self):
        room, clock, h, (a, b, c) = ready_room(['Ala', 'Bob', 'Cid'])
        send(room, h, t='start', game='marathon')
        run_out(room, clock, 'between')
        room.disconnect(b)
        room.disconnect(c)
        clock.advance(BETWEEN)
        self.assertEqual(room.phase, 'results')
        self.assertEqual(len(room.final), 3)


if __name__ == '__main__':
    unittest.main()
