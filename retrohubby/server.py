"""Local HTTP + WebSocket server: the phone page, the host screen and /ws."""
from __future__ import annotations

import ipaddress
import json
import mimetypes
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__
from .ws import Closed, Connection, accept_key

WEB = Path(__file__).parent / 'web'
PORT = 8642
PAGES = {'/': 'phone.html', '/host': 'host.html'}
TYPES = {'.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css',
         '.ttf': 'font/ttf', '.svg': 'image/svg+xml', '.html': 'text/html; charset=utf-8',
         '.txt': 'text/plain; charset=utf-8'}
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
       "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


def private(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    return ip.version == 4 and ip.is_private and not ip.is_loopback and not ip.is_link_local


def addresses() -> list:
    """Private IPv4 addresses of this computer, the one with the default route first."""
    found = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(('192.0.2.1', 9))   # no packet is sent for UDP connect
            found.append(probe.getsockname()[0])
    except OSError:
        pass
    try:
        found.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    return [a for a in dict.fromkeys(found) if private(a)]


class Handler(BaseHTTPRequestHandler):
    server_version = 'RetroHubby/' + __version__
    protocol_version = 'HTTP/1.1'

    def log_message(self, *_):
        pass

    def send(self, code: int, body: bytes, mime: str = 'text/plain; charset=utf-8'):
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', CSP)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def loopback(self) -> bool:
        return self.client_address[0] in ('127.0.0.1', '::1')

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = self.path.split('?')[0].split('#')[0]
        if path == '/ws':
            return self.upgrade()
        if path == '/ping':
            return self.send(200, b'RetroHubby')
        if path == '/info':   # the phone shows the host's language before joining
            return self.send(200, json.dumps({'lang': self.server.room.settings['lang']}).encode(),
                             'application/json')
        if path == '/host' and not self.loopback():
            return self.send(403, b'The host screen opens only on this computer.')
        name = PAGES.get(path, path.lstrip('/'))
        file = (WEB / name).resolve()
        if not name or not file.is_file() or WEB.resolve() not in file.parents:
            return self.send(404, b'Not found')
        mime = TYPES.get(file.suffix) or mimetypes.guess_type(str(file))[0] or 'application/octet-stream'
        self.send(200, file.read_bytes(), mime)

    def upgrade(self):
        host = self.headers.get('Host', '')
        origin = self.headers.get('Origin')
        key = self.headers.get('Sec-WebSocket-Key')
        if (self.headers.get('Upgrade', '').lower() != 'websocket' or not key
                or origin not in ('http://' + host, 'https://' + host)):
            return self.send(403, b'Forbidden')
        self.send_response(101)
        self.send_header('Upgrade', 'websocket')
        self.send_header('Connection', 'Upgrade')
        self.send_header('Sec-WebSocket-Accept', accept_key(key))
        self.end_headers()
        self.wfile.flush()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.connection.settimeout(None)
        conn = Connection(self.rfile, self.wfile)
        room = self.server.room
        loopback = self.loopback()
        try:
            while not conn.closed:
                room.handle(conn, conn.read(), loopback)
        except (Closed, OSError, UnicodeDecodeError, ValueError):
            pass
        finally:
            conn.closed = True
            room.disconnect(conn)
            self.close_connection = True


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, room, port: int = PORT, bind: str = '0.0.0.0'):
        try:
            super().__init__((bind, port), Handler)
        except OSError:
            super().__init__((bind, 0), Handler)   # preferred port busy: take any free one
        self.room = room
        self.port = self.server_address[1]
        self.thread = threading.Thread(target=self.serve_forever, daemon=True)

    def start(self):
        self.thread.start()
        return self

    def stop(self):
        self.shutdown()
        self.server_close()
