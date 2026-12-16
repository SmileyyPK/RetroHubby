"""Minimal RFC 6455 WebSocket server side (text frames only), standard library only.

Browsers send small JSON messages, so this supports exactly what RetroHubby needs:
masked client frames, fragmentation, ping/pong, close, and a size limit.
"""
from __future__ import annotations

import base64
import hashlib
import struct
import threading

GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'
MAX_MESSAGE = 96 * 1024  # an avatar drawing is the largest message


class Closed(Exception):
    pass


def accept_key(key: str) -> str:
    return base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()


def encode(opcode: int, payload: bytes) -> bytes:
    head = bytes([0x80 | opcode])
    n = len(payload)
    if n < 126:
        head += bytes([n])
    elif n < 65536:
        head += bytes([126]) + struct.pack('!H', n)
    else:
        head += bytes([127]) + struct.pack('!Q', n)
    return head + payload


class Connection:
    """One upgraded socket. read() blocks; send() is safe from any thread."""

    def __init__(self, rfile, wfile):
        self.rfile, self.wfile = rfile, wfile
        self.lock = threading.Lock()
        self.closed = False

    def _exact(self, n: int) -> bytes:
        data = self.rfile.read(n)
        if data is None or len(data) < n:
            raise Closed
        return data

    def _frame(self):
        b1, b2 = self._exact(2)
        fin, opcode = b1 & 0x80, b1 & 0x0F
        if b1 & 0x70 or not b2 & 0x80:  # no extensions, client frames must be masked
            raise Closed
        n = b2 & 0x7F
        if n == 126:
            n = struct.unpack('!H', self._exact(2))[0]
        elif n == 127:
            n = struct.unpack('!Q', self._exact(8))[0]
        if n > MAX_MESSAGE:
            raise Closed
        mask = self._exact(4)
        data = bytearray(self._exact(n))
        for i in range(n):
            data[i] ^= mask[i & 3]
        return bool(fin), opcode, bytes(data)

    def read(self) -> str:
        parts, total = [], 0
        while True:
            fin, opcode, data = self._frame()
            if opcode == 0x8:
                self.close()
                raise Closed
            if opcode == 0x9:
                self._write(encode(0xA, data))
                continue
            if opcode == 0xA:
                continue
            if opcode not in (0x0, 0x1, 0x2) or (opcode == 0 and not parts) or (opcode and parts):
                raise Closed
            parts.append(data)
            total += len(data)
            if total > MAX_MESSAGE:
                raise Closed
            if fin:
                return b''.join(parts).decode('utf-8')

    def _write(self, frame: bytes):
        with self.lock:
            if self.closed:
                return False
            try:
                self.wfile.write(frame)
                self.wfile.flush()
                return True
            except OSError:
                self.closed = True
                return False

    def send(self, text: str) -> bool:
        return self._write(encode(0x1, text.encode('utf-8')))

    def close(self):
        if not self.closed:
            self._write(encode(0x8, b'\x03\xe8'))
        self.closed = True
