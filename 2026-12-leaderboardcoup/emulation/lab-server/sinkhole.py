#!/usr/bin/env python3
"""Stand-in for attacker infrastructure on the isolated network (stdlib only).

DNS answers every A query with our own address; HTTP/HTTPS log every request and
answer eth_call with an XOR-encoded URL; ports 406/408 accept the backdoor's
WebSocket. Nothing is forwarded anywhere. Log: one JSON object per line.
"""
import argparse
import base64
import hashlib
import json
import socket
import socketserver
import ssl
import struct
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

XOR_KEY = bytes.fromhex("ef50ab47")  # from the JFrog analysis
LOG_LOCK = threading.Lock()
SEEN = set()
CFG = None


def log(kind, **fields):
    row = {"time": datetime.now(timezone.utc).isoformat(), "kind": kind, **fields}
    with LOG_LOCK, open(CFG.log, "a") as f:
        f.write(json.dumps(row) + "\n")


def encoded_c2(url):
    raw = url.encode()
    if len(raw) > 32:
        raise ValueError("C2 URL must fit in 32 bytes")
    raw = raw.ljust(32, b"\0")
    return "0x" + bytes(b ^ XOR_KEY[i % 4] for i, b in enumerate(raw)).hex()


class DNS(socketserver.BaseRequestHandler):
    def handle(self):
        data, sock = self.request
        if len(data) < 17:
            return
        i, labels = 12, []
        while i < len(data) and data[i]:
            labels.append(data[i + 1:i + 1 + data[i]].decode("ascii", "replace"))
            i += data[i] + 1
        question = data[12:i + 5]
        if len(question) < i + 5 - 12:
            return
        qtype = struct.unpack(">H", question[-4:-2])[0]
        log("dns", name=".".join(labels), qtype=qtype, src=self.client_address[0])
        answer = b""
        if qtype == 1:
            answer = b"\xc0\x0c" + struct.pack(">HHIH", 1, 1, 30, 4) + socket.inet_aton(CFG.ip)
        header = data[:2] + struct.pack(">HHHHH", 0x8180, 1, 1 if answer else 0, 0, 0)
        sock.sendto(header + question + answer, self.client_address)


class Web(BaseHTTPRequestHandler):
    server_version = "nginx"
    sys_version = ""

    def _serve(self):
        length = min(int(self.headers.get("Content-Length") or 0), 20_000_000)
        body = self.rfile.read(length)
        log("http", method=self.command, host=self.headers.get("Host"), path=self.path,
            headers=dict(self.headers), body_len=len(body),
            body_sha256=hashlib.sha256(body).hexdigest(),
            body_head=body[:2000].decode("utf-8", "replace"), src=self.client_address[0])
        if b"eth_call" in body:
            reply = json.dumps({"jsonrpc": "2.0", "id": 1, "result": encoded_c2(CFG.c2)})
        elif self.path.endswith("nodes.json"):
            reply = json.dumps([CFG.c2])
        else:
            reply = '{"status":"ok"}'
        out = reply.encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = do_PUT = _serve

    def log_message(self, *args):
        pass


class WebSock(socketserver.BaseRequestHandler):
    def handle(self):
        conn = self.request
        conn.settimeout(120)
        req = conn.recv(4096).decode("latin-1")
        key = next((ln.split(":", 1)[1].strip() for ln in req.split("\r\n")
                    if ln.lower().startswith("sec-websocket-key:")), None)
        log("ws-connect", request=req[:1000], src=self.client_address[0])
        if not key:
            return
        accept = base64.b64encode(hashlib.sha1(
            (key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        conn.sendall(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
                      f"Connection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n").encode())
        try:
            while True:
                head = conn.recv(2)
                if len(head) < 2 or head[0] & 0x0F == 8:
                    return
                n = head[1] & 0x7F
                if n == 126:
                    n = struct.unpack(">H", conn.recv(2))[0]
                mask = conn.recv(4) if head[1] & 0x80 else b"\0\0\0\0"
                data = b""
                while len(data) < min(n, 65535):
                    chunk = conn.recv(min(n, 65535) - len(data))
                    if not chunk:
                        return
                    data += chunk
                msg = bytes(b ^ mask[i % 4] for i, b in enumerate(data)).decode("utf-8", "replace")
                log("ws-message", message=msg[:2000], src=self.client_address[0])
                reply = "pong" if msg == "ping" else "getinfo" if msg.startswith("ready;") else None
                if msg.startswith("ready;") and msg.count(";") >= 2:
                    SEEN.add(msg.split(";")[1])
                elif msg.startswith("info;;;;") and CFG.module:
                    reply = "task;Stealer"   # invented: the real task format is not published
                if reply:
                    conn.sendall(bytes([0x81, len(reply)]) + reply.encode())
        except OSError:
            return


class Modules(Web):
    """Port 408 as AIR describes it: GET /task/<name>, gated on an earlier check-in."""

    def do_GET(self):
        agent = self.headers.get("User-Agent", "")
        log("module-request", path=self.path, agent=agent, src=self.client_address[0])
        if not self.path.startswith("/task/"):
            code, out = 400, b"Bad request: unknown type"
        elif agent not in SEEN or not CFG.module:
            code, out = 403, b"Access denied"
        else:
            with open(CFG.module, "rb") as f:
                code, out = 200, f.read()
        self.send_response(code)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


class Upload(socketserver.BaseRequestHandler):
    """Port 1488: stealer;<id> line, 8-byte length, archive. Only size and hash are kept."""

    def handle(self):
        self.request.settimeout(30)
        data = b""
        try:
            while len(data) < 20_000_000:
                chunk = self.request.recv(65536)
                if not chunk:
                    break
                data += chunk
        except OSError:
            pass
        head, _, rest = data.partition(b"\n")
        log("upload", port=1488, hello=head.decode("ascii", "replace")[:40], bytes=len(rest[8:]),
            sha256=hashlib.sha256(rest[8:]).hexdigest(), zip=rest[8:10] == b"PK", src=self.client_address[0])


class Threaded(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    global CFG
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ip", required=True, help="address to bind and to answer DNS with")
    ap.add_argument("--c2", default="http://c2.lab", help="URL handed out to the sample")
    ap.add_argument("--cert")
    ap.add_argument("--key")
    ap.add_argument("--log", default="sinkhole.jsonl")
    ap.add_argument("--module", help="harmless stand-in module served on 408")
    ap.add_argument("--port-offset", type=int, default=0, help="add to all ports (testing)")
    CFG = ap.parse_args()
    encoded_c2(CFG.c2)
    off = CFG.port_offset

    servers = [socketserver.ThreadingUDPServer((CFG.ip, 53 + off), DNS),
               ThreadingHTTPServer((CFG.ip, 80 + off), Web),
               Threaded((CFG.ip, 406 + off), WebSock),
               ThreadingHTTPServer((CFG.ip, 408 + off), Modules),
               Threaded((CFG.ip, 1488 + off), Upload)]
    if CFG.cert and CFG.key:
        tls = ThreadingHTTPServer((CFG.ip, 443 + off), Web)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(CFG.cert, CFG.key)
        tls.socket = ctx.wrap_socket(tls.socket, server_side=True, do_handshake_on_connect=False)
        servers.append(tls)
    for s in servers:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    print(f"sinkhole listening on {CFG.ip}, log {CFG.log}", flush=True)
    threading.Event().wait()


if __name__ == "__main__":
    main()
