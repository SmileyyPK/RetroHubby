"""The real HTTP + WebSocket server over loopback, with a raw-socket client."""
import base64
import json
import os
import socket
import struct
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from retrohubby.room import Room
from retrohubby.server import Server, private
from retrohubby.settings import Settings
from retrohubby.ws import MAX_MESSAGE, accept_key


class Client:
    def __init__(self, port, origin=None):
        self.sock = socket.create_connection(('127.0.0.1', port), timeout=5)
        key = base64.b64encode(os.urandom(16)).decode()
        host = '127.0.0.1:%d' % port
        self.sock.sendall(('GET /ws HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                           'Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\nOrigin: %s\r\n\r\n'
                           % (host, key, origin or 'http://' + host)).encode())
        head = b''
        while b'\r\n\r\n' not in head:
            chunk = self.sock.recv(1)
            if not chunk:
                break
            head += chunk
        self.status = int(head.split()[1])
        self.accept = accept_key(key) in head.decode()

    def frame(self, opcode, payload, fin=True):
        mask = os.urandom(4)
        n = len(payload)
        head = bytes([(0x80 if fin else 0) | opcode])
        if n < 126:
            head += bytes([0x80 | n])
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack('!H', n)
        else:
            head += bytes([0x80 | 127]) + struct.pack('!Q', n)
        self.sock.sendall(head + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(payload)))

    def send(self, **msg):
        self.frame(1, json.dumps(msg).encode())

    def exact(self, n):
        data = b''
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise ConnectionError
            data += chunk
        return data

    def recv(self):
        b1, b2 = self.exact(2)
        n = b2 & 0x7F
        if n == 126:
            n = struct.unpack('!H', self.exact(2))[0]
        elif n == 127:
            n = struct.unpack('!Q', self.exact(8))[0]
        data = self.exact(n)
        return b1 & 0x0F, data

    def until(self, kind):
        while True:
            op, data = self.recv()
            if op == 1:
                msg = json.loads(data)
                if msg['t'] == kind:
                    return msg

    def close(self):
        self.sock.close()


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.room = Room(Settings(Path(tempfile.mkdtemp()) / 's.json'), code='KQWZ')
        self.server = Server(self.room, port=0, bind='127.0.0.1').start()
        self.port = self.server.port

    def tearDown(self):
        self.room.close()
        self.server.stop()

    def get(self, path):
        return urllib.request.urlopen('http://127.0.0.1:%d%s' % (self.port, path), timeout=5)

    def test_pages_and_headers(self):
        with self.get('/?room=KQWZ') as r:
            self.assertIn(b'phone.js', r.read())
            self.assertIn("frame-ancestors 'none'", r.headers['Content-Security-Policy'])
        with self.get('/host') as r:
            self.assertIn(b'host.js', r.read())
        with self.get('/i18n.json') as r:
            self.assertEqual(r.headers['Content-Type'], 'application/json')
        for bad in ('/../server.py', '/%2e%2e/server.py', '/nope.js', '/fonts'):
            with self.assertRaises(urllib.error.HTTPError) as err:
                self.get(bad)
            self.assertEqual(err.exception.code, 404)
        with self.get('/info') as r:
            self.assertEqual(json.loads(r.read()), {'lang': 'en'})
        with self.get('/ping') as r:
            self.assertEqual(r.read(), b'RetroHubby')

    def test_cross_site_socket_is_refused(self):
        client = Client(self.port, origin='http://evil.example')
        self.assertEqual(client.status, 403)
        client.close()

    def test_host_and_phone_over_websocket(self):
        host = Client(self.port)
        self.assertEqual(host.status, 101)
        self.assertTrue(host.accept)
        host.send(t='host', token=self.room.host_token)
        self.assertEqual(host.until('state')['room'], 'KQWZ')

        phone = Client(self.port)
        phone.send(t='join', room='kqwz', name='Ala')
        welcome = phone.until('welcome')
        self.assertEqual(phone.until('state')['me']['name'], 'Ala')
        players = host.until('state')['players']
        self.assertEqual(players[0]['name'], 'Ala')

        # Fragmented message + ping in between.
        text = json.dumps({'t': 'ready', 'value': True}).encode()
        phone.frame(1, text[:5], fin=False)
        phone.frame(9, b'hi')
        op, data = phone.recv()
        self.assertEqual((op, data), (0xA, b'hi'))
        phone.frame(0, text[5:])
        self.assertTrue(phone.until('state')['me']['ready'])

        # Phone drops; host sees it offline; the token brings the same player back.
        phone.close()
        while host.until('state')['players'][0]['connected']:
            pass
        again = Client(self.port)
        again.send(t='join', room='KQWZ', token=welcome['token'])
        self.assertEqual(again.until('welcome')['id'], welcome['id'])
        again.close()
        host.close()

    def test_oversized_message_closes_socket(self):
        client = Client(self.port)
        with self.assertRaises((ConnectionError, OSError)):
            client.frame(1, b'x' * (MAX_MESSAGE + 1))
            client.recv()
        client.close()

    def test_private_addresses(self):
        self.assertTrue(private('192.168.1.20'))
        self.assertTrue(private('10.0.0.5'))
        self.assertFalse(private('127.0.0.1'))
        self.assertFalse(private('169.254.1.1'))
        self.assertFalse(private('8.8.8.8'))
        self.assertFalse(private('nonsense'))


if __name__ == '__main__':
    unittest.main()
