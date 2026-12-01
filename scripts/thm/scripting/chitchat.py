#!/usr/bin/env python3
"""THM Scripting, Task 3: talk to the UDP server, decrypt AES-GCM flags until the SHA256 matches.

Usage: chitchat.py <host>
Protocol: "hello" -> hint, "ready" -> key, iv and SHA256 of the real flag,
"final" -> ciphertext packet, then a second "final" -> 16-byte GCM tag.
Each round returns a different candidate; only one hashes to the checksum.
"""
import hashlib
import re
import socket
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HOST, PORT = sys.argv[1], 4000
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(6)


def ask(payload: bytes) -> bytes:
    sock.sendto(payload, (HOST, PORT))
    return sock.recvfrom(8192)[0]


ask(b"hello")
info = ask(b"ready")
key = re.search(rb"key:(\S+)", info).group(1)
iv = re.search(rb"iv:(\S+)", info).group(1)
checksum = info.split(b"checksum of ")[1].split(b" send final")[0]
print(f"[+] key={key.decode()} iv={iv.decode()} sha256={checksum.hex()}")

aes = AESGCM(key)
for attempt in range(1, 501):
    ciphertext = ask(b"final")
    tag = ask(b"final")
    plaintext = aes.decrypt(iv, ciphertext + tag, None)  # PyCA wants ct||tag
    if hashlib.sha256(plaintext).digest() == checksum:
        print(f"[+] attempt {attempt}: {plaintext.decode()}  (sha256 matches)")
        break
    print(f"[-] attempt {attempt}: {plaintext.decode()}  (wrong checksum)")
