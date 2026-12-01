#!/usr/bin/env python3
"""THM Scripting, Task 2: chase the port-hopping web server.

Usage: portchase.py <host> [first_port]
Each live port answers an HTTP GET with "<operation> <number> <next_port>" and only stays up
for ~4 seconds before the server moves on, so we hammer the next port until it answers.
Start from 0, apply every operation in order, stop on "STOP" (or port 9765).
"""
import socket
import sys
import time

HOST = sys.argv[1]
port = int(sys.argv[2]) if len(sys.argv) > 2 else 1337
OPS = {
    "add": lambda a, b: a + b,
    "minus": lambda a, b: a - b,
    "multiply": lambda a, b: a * b,
    "divide": lambda a, b: a / b,
}


def get(port_number: int) -> str | None:
    """Raw-socket HTTP GET; None while the port is not live yet."""
    try:
        with socket.create_connection((HOST, port_number), timeout=2) as s:
            s.sendall(f"GET / HTTP/1.1\r\nHost: {HOST}:{port_number}\r\n\r\n".encode())
            data = b""
            while chunk := s.recv(4096):
                data += chunk
    except OSError:
        return None
    return data.split(b"\r\n\r\n", 1)[-1].decode(errors="replace").strip()


number = 0.0
seen = []
while True:
    body = get(port)
    if body is None:
        time.sleep(0.1)
        continue
    if body in seen[-1:]:  # same port answered twice before rotating; ignore the repeat
        time.sleep(0.1)
        continue
    seen.append(body)
    parts = body.split()
    if parts[0] == "STOP" or port == 9765:
        print(f"[*] port {port}: {body}")
        break
    op, value, next_port = parts[0], float(parts[1]), int(parts[2])
    number = OPS[op](number, value)
    print(f"[+] port {port:>5}: {op:<8} {parts[1]:>6} -> {number:.4f}  (next {next_port})")
    port = next_port

print(f"[=] final number: {number:.2f}")
