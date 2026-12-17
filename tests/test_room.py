import tempfile
import unittest
from pathlib import Path

from retrohubby.room import BETWEEN, HOST_GONE, clean_name, new_code
from tests.helpers import FakeConn, host, join, make_room, send


class RoomTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.room, self.clock = make_room(self.tmp)

    def test_code_and_names(self):
        code = new_code()
        self.assertEqual(len(code), 4)
        self.assertTrue(all(c not in 'AEIOU01' for c in code))
        self.assertEqual(clean_name('  Ala\n  ma\tkota  '), 'Ala ma kota')
        self.assertEqual(len(clean_name('x' * 40)), 16)
        self.assertEqual(clean_name(None), '')

    def test_host_needs_token_and_loopback(self):
        bad = FakeConn()
        send(self.room, bad, True, t='host', token='nope')
        self.assertEqual(bad.last('error')['code'], 'auth')
        self.assertTrue(bad.closed)
        remote = FakeConn()
        send(self.room, remote, False, t='host', token=self.room.host_token)
        self.assertTrue(remote.closed)
        ok = host(self.room)
        self.assertEqual(ok.last()['role'], 'host')
        self.assertEqual(ok.last()['room'], 'BCDF')

    def test_join_errors(self):
        wrong = FakeConn()
        send(self.room, wrong, t='join', room='ZZZZ', name='Ala')
        self.assertEqual(wrong.last('error')['code'], 'room')
        empty = FakeConn()
        send(self.room, empty, t='join', room='bcdf', name='   ')
        self.assertEqual(empty.last('error')['code'], 'name')
        join(self.room, 'Ala')
        same = join(self.room, 'ALA')
        self.assertEqual(same.last('error')['code'], 'name_taken')
        for i in range(self.room.max_players - 1):
            join(self.room, 'P%d' % i)
        full = join(self.room, 'Late')
        self.assertEqual(full.last('error')['code'], 'full')

    def test_lowercase_code_and_colors(self):
        a = join(self.room, 'Ala')
        b = join(self.room, 'Bob')
        self.assertEqual(a.last('welcome')['room'], 'BCDF')
        colors = {p.color for p in self.room.players.values()}
        self.assertEqual(len(colors), 2)
        self.assertEqual(b.last()['me']['name'], 'Bob')

    def test_reconnect_keeps_player_and_score(self):
        h = host(self.room)
        a = join(self.room, 'Ala')
        welcome = a.last('welcome')
        self.room.players[welcome['id']].evening = 1234
        self.room.disconnect(a)
        self.assertFalse(h.last()['players'][0]['connected'])
        again = join(self.room, '', token=welcome['token'])
        self.assertEqual(again.last('welcome')['id'], welcome['id'])
        self.assertEqual(again.last()['me']['evening'], 1234)
        self.assertEqual(len(self.room.players), 1)
        # A second tab with the same token replaces the first socket.
        third = join(self.room, '', token=welcome['token'])
        self.assertTrue(again.closed)
        self.assertEqual(again.last('bye')['reason'], 'replaced')
        self.assertTrue(third.last()['me']['connected'])

    def test_lost_token_takes_over_offline_player_by_name(self):
        a = join(self.room, 'Ala')
        pid = a.last('welcome')['id']
        self.room.players[pid].evening = 900
        for i in range(self.room.max_players - 1):
            join(self.room, 'P%d' % i)
        self.room.disconnect(a)
        # A new browser without the token: same name, even in a full room, gets the old player back.
        back = join(self.room, ' ala ')
        welcome = back.last('welcome')
        self.assertEqual(welcome['id'], pid)
        self.assertEqual(welcome['name'], 'Ala')
        self.assertEqual(back.last()['me']['evening'], 900)
        self.assertEqual(len(self.room.players), self.room.max_players)
        # While that player is connected the name stays taken.
        self.assertEqual(join(self.room, 'ALA').last('error')['code'], 'name_taken')

    def test_rename_and_clear_avatar_in_the_lobby(self):
        h = host(self.room)
        a = join(self.room, 'Ala')
        b = join(self.room, 'Bob')
        send(self.room, a, t='rename', name='  Alicja ')
        self.assertEqual(a.last()['me']['name'], 'Alicja')
        send(self.room, a, t='rename', name='bob')
        self.assertEqual(a.last('error'), {'t': 'error', 'code': 'name_taken', 'soft': True})
        send(self.room, a, t='rename', name='   ')
        self.assertEqual(a.last('error')['code'], 'name')
        self.assertEqual(self.room.players[1].name, 'Alicja')
        self.assertFalse(a.closed)
        send(self.room, a, t='avatar', data='data:image/png;base64,AAAA')
        send(self.room, a, t='avatar', data=None)
        self.assertIsNone(self.room.players[1].avatar)
        self.assertEqual(h.last('avatar'), {'t': 'avatar', 'id': 1, 'data': None})
        for conn in (a, b):
            send(self.room, conn, t='ready', value=True)
        send(self.room, h, t='start', game='reflex')
        send(self.room, a, t='rename', name='Ola')             # not during a game
        self.assertEqual(self.room.players[1].name, 'Alicja')

    def test_avatar_validation_and_forwarding(self):
        h = host(self.room)
        a = join(self.room, 'Ala')
        send(self.room, a, t='avatar', data='javascript:alert(1)')
        self.assertIsNone(self.room.players[1].avatar)
        png = 'data:image/png;base64,iVBORw0KGgo='
        send(self.room, a, t='avatar', data=png)
        self.assertEqual(h.last('avatar')['data'], png)
        late_host = host(self.room)
        self.assertEqual(late_host.last('avatar')['data'], png)

    def test_start_needs_two_ready_players(self):
        h = host(self.room)
        a = join(self.room, 'Ala')
        b = join(self.room, 'Bob')
        send(self.room, a, t='ready', value=True)
        send(self.room, h, t='start', game='reflex')
        self.assertEqual(self.room.phase, 'lobby')
        send(self.room, b, t='ready', value=True)
        send(self.room, a, t='start', game='reflex')    # phones cannot start
        self.assertEqual(self.room.phase, 'lobby')
        send(self.room, h, t='start', game='unknown')
        self.assertEqual(self.room.phase, 'lobby')
        send(self.room, h, t='start', game='reflex')
        self.assertEqual(self.room.phase, 'game')
        self.assertTrue(a.last()['playing'])
        self.assertEqual(h.last()['game']['step'], 'intro')

    def test_late_joiner_waits_for_next_game(self):
        h = host(self.room)
        for name in ('Ala', 'Bob'):
            send(self.room, join(self.room, name), t='ready', value=True)
        send(self.room, h, t='start', game='reflex')
        late = join(self.room, 'Cid')
        state = late.last()
        self.assertEqual(state['phase'], 'game')
        self.assertFalse(state['playing'])
        self.assertIsNone(state['game'])

    def test_settings_and_kick(self):
        h = host(self.room)
        send(self.room, h, t='settings', values={'lang': 'pl', 'rounds': 8, 'volume': 50, 'scale': 115,
                                                 'motion': False, 'evil': 1})
        self.assertEqual(self.room.settings.data, {'lang': 'pl', 'rounds': 8, 'max_players': 8, 'volume': 50,
                                                   'scale': 115, 'motion': False})
        send(self.room, h, t='settings', values={'volume': 33, 'scale': True, 'motion': 'no'})
        send(self.room, h, t='settings', values={'scale': 130})
        self.assertEqual((self.room.settings['volume'], self.room.settings['scale']), (50, 115))
        a = join(self.room, 'Ala')
        self.assertEqual(a.last()['lang'], 'pl')
        self.assertFalse(a.last()['motion'])            # phones calm down too
        send(self.room, a, t='settings', values={'lang': 'en'})   # ignored from a phone
        self.assertEqual(self.room.settings['lang'], 'pl')
        send(self.room, h, t='kick', id=1)
        self.assertEqual(a.last('bye')['reason'], 'kicked')
        self.assertEqual(self.room.players, {})

    def test_quits_when_host_screen_closed(self):
        h = host(self.room)
        self.room.disconnect(h)
        self.clock.advance(HOST_GONE / 2)
        h2 = host(self.room)          # a reload in time cancels the quit
        self.clock.advance(HOST_GONE)
        self.assertFalse(self.room.closed.is_set())
        self.room.disconnect(h2)
        self.clock.advance(HOST_GONE + 1)
        self.assertTrue(self.room.closed.is_set())

    def test_garbage_is_ignored(self):
        conn = FakeConn()
        for text in ('', 'null', '[]', '{"t": 5}', '{"x": 1}', '{"t": "input"}'):
            self.room.handle(conn, text)
        self.assertEqual(conn.sent, [])

    def test_host_quit(self):
        h = host(self.room)
        a = join(self.room, 'Ala')
        send(self.room, h, t='quit')
        self.assertTrue(self.room.closed.is_set())
        self.assertTrue(a.closed)


if __name__ == '__main__':
    unittest.main()
