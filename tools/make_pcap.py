#!/usr/bin/env python3
"""Write a pcap of the stand-in's WebSocket handshake, to test the Suricata rule (stdlib only)."""
import struct
import sys

CLIENT, SERVER = (bytes([10, 0, 0, 14]), 50000), (bytes([10, 0, 0, 24]), 406)
REQUEST = (b"GET / HTTP/1.1\r\nHost: moooooooooooops.cv:406\r\nUpgrade: websocket\r\n"
           b"Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
           b"Sec-WebSocket-Version: 13\r\n\r\n")
RESPONSE = b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n"


def checksum(data):
    data += b"\0" * (len(data) % 2)
    total = sum(struct.unpack(f">{len(data) // 2}H", data))
    while total >> 16:
        total = (total & 0xffff) + (total >> 16)
    return ~total & 0xffff


def packet(src, dst, seq, ack, flags, payload=b""):
    tcp = struct.pack(">HHIIBBHHH", src[1], dst[1], seq, ack, 0x50, flags, 64240, 0, 0) + payload
    pseudo = src[0] + dst[0] + struct.pack(">BBH", 0, 6, len(tcp))
    tcp = tcp[:16] + struct.pack(">H", checksum(pseudo + tcp)) + tcp[18:]
    ip = struct.pack(">BBHHHBBH", 0x45, 0, 20 + len(tcp), 1, 0, 64, 6, 0) + src[0] + dst[0]
    ip = ip[:10] + struct.pack(">H", checksum(ip)) + ip[12:]
    return b"\x02" * 6 + b"\x04" * 6 + b"\x08\x00" + ip + tcp


SYN, ACK, PSH = 0x02, 0x10, 0x08
c, s = 1000, 9000
frames = [packet(CLIENT, SERVER, c, 0, SYN), packet(SERVER, CLIENT, s, c + 1, SYN | ACK),
          packet(CLIENT, SERVER, c + 1, s + 1, ACK),
          packet(CLIENT, SERVER, c + 1, s + 1, PSH | ACK, REQUEST),
          packet(SERVER, CLIENT, s + 1, c + 1 + len(REQUEST), PSH | ACK, RESPONSE),
          packet(CLIENT, SERVER, c + 1 + len(REQUEST), s + 1 + len(RESPONSE), ACK)]
with open(sys.argv[1], "wb") as out:
    out.write(struct.pack("<IHHiIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1))
    for number, frame in enumerate(frames):
        out.write(struct.pack("<IIII", 1, number * 1000, len(frame), len(frame)) + frame)
