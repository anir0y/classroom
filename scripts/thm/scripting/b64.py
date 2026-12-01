#!/usr/bin/env python3
"""THM Scripting, Task 1: undo 50 layers of base64.  Usage: b64.py <file>"""
import base64
import sys

data = open(sys.argv[1], "rb").read()
for _ in range(50):
    data = base64.b64decode(data)
print(data.decode())
