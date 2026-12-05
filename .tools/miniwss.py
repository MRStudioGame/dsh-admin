# -*- coding: utf-8 -*-
"""极简 WebSocket 客户端（标准库实现），用于 Edge CDP。"""
import base64, hashlib, json, os, socket, struct, urllib.request
from urllib.parse import urlparse


class WS:
    def __init__(self, url, timeout=30):
        u = urlparse(url)
        self.sock = socket.create_connection((u.hostname, u.port or 80), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        path = u.path + ('?' + u.query if u.query else '')
        req = (f"GET {path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\n"
               f"Upgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(req.encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            buf += self.sock.recv(4096)
        assert b'101' in buf.split(b'\r\n')[0], buf[:200]

    def send(self, text):
        data = text.encode()
        mask = os.urandom(4)
        n = len(data)
        if n < 126:
            hdr = bytes([0x81, 0x80 | n])
        elif n < 65536:
            hdr = bytes([0x81, 0x80 | 126]) + struct.pack('!H', n)
        else:
            hdr = bytes([0x81, 0x80 | 127]) + struct.pack('!Q', n)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(hdr + mask + masked)

    def _recv_n(self, n):
        out = b''
        while len(out) < n:
            c = self.sock.recv(n - len(out))
            if not c:
                raise EOFError()
            out += c
        return out

    def recv(self):
        h = self._recv_n(2)
        op = h[0] & 0x0f
        n = h[1] & 0x7f
        if n == 126:
            n = struct.unpack('!H', self._recv_n(2))[0]
        elif n == 127:
            n = struct.unpack('!Q', self._recv_n(8))[0]
        if h[1] & 0x80:
            mask = self._recv_n(4)
            data = bytes(b ^ mask[i % 4] for i, b in enumerate(self._recv_n(n)))
        else:
            data = self._recv_n(n)
        if op == 0x9:  # ping
            self.sock.sendall(bytes([0x8a, 0x80]) + os.urandom(4))
            return self.recv()
        if op == 0x8:
            raise EOFError()
        return data.decode('utf-8', 'replace')

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass
