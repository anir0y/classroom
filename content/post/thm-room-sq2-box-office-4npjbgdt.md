---
title: "TryHackMe Box Office: MP4 and ELF Polyglot with a Sokoban"
date: 2026-12-25T14:23:00+05:30
lastmod: 2026-12-25T14:23:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-sq2/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Side Quest
  - file forensics
  - polyglot
  - ELF
  - MP4
  - reverse engineering

draft: false
description: "TryHackMe Box Office walkthrough: find a hidden MP4 atom, patch 64 bytes to turn the video into an ELF polyglot, and solve the Sokoban inside with BFS."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|SQ2: Box Office |![SQ2 Box Office room icon](https://cdn-images.tryhackme.com/room-icons/63588b5ef586912c7d03c4f0-1795766750932)|

SQ2: Box Office is the second stop of the 2026 Side Quest, right after [The Unwinnable Game](/post/thm-room-sq1-unwinnable-game/). This time there is no target machine at all. The Bandit Yeti sends a video message, says "look deep within, it's the game that we play", and the only task is to recover a code in the form `ABC-DEFGH`.

Both halves of that hint are literal. The video file has something deep inside it, and what is inside is a game. If you have done [File Carving](/post/thm-room-filecarving/) or the [0x41haz](/post/thm-room-0x41haz/) ELF header repair, this room feels like the two of them combined. Everything here was done offline on the downloaded file.

## Press play first

The download is a 9.8 MB MP4: 46 seconds, 1920x1080 H.264 video with an AAC audio track. `ffprobe` reports nothing unusual, and it plays normally.

![The Bandit Yeti grinning at the camera in the video message](/img/thm-sq2/01-yeti-video.png)

A file that plays perfectly only tells you that the player found what it needed. Players skip the parts they do not understand, so the next step is to look at the container itself.

## Walking the MP4 atoms

An MP4 is a flat list of boxes (atoms), each with a 4-byte length and a 4-byte type. A few lines of Python list the top level:

```python
import struct
d = open("message.mp4", "rb").read()
o = 0
while o < len(d):
    n, t = struct.unpack(">I4s", d[o:o+8])
    print(o, n, t, d[o+8:o+40])
    o += n
```

```text
0        32       ftyp
32       36417    moov
36449    8        free
36457    9809438  mdat
9845895  7487     free   \nA video I leave for the fools who ascend,
```

There are two `free` atoms. That type means "unused space, ignore me", so every player skips it. The first is empty padding, which is normal. The second one sits at the very end and carries 7,479 bytes of data. Carve it out and read it:

```bash
dd if=message.mp4 of=free.bin bs=1 skip=9845903
strings -n 6 free.bin | head -5
```

```text
A video I leave for the fools who ascend,
but films become fangs when the first bytes you bend.
Strike the head from the reel, sixty-four runes overwrite,
and the elf beneath wakes to greet you tonight.
7f454c4602010100000000000000000002003e0001000000163ed60000000000de3d960000000000000000000000000000000000400038000100000000000000
```

The poem is the instruction. That hex string is 64 bytes long and starts with `7f 45 4c 46`, the ELF magic, and 64 bytes is exactly the size of a 64-bit ELF header.

{{< ad >}}

## Waking the elf

Overwrite the first 64 bytes of a copy of the video with that header:

```python
import re
d = bytearray(open("message.mp4", "rb").read())
h = re.search(rb"7f454c46[0-9a-f]{120}", d)[0]
d[:64] = bytes.fromhex(h.decode())
open("yeti.elf", "wb").write(d)
```

```bash
file yeti.elf
  # ELF 64-bit LSB executable, x86-64, version 1 (SYSV), statically linked, no section header
```

The file is an MP4 and ELF polyglot. The header fields show how the two formats share one file:

- The program header offset is `0x963dde`, which is inside that last `free` atom, just after the poem.
- That single program header maps the whole file at `0x400000` as read and execute, video data included.
- The entry point `0xd63e16` is file offset `0x963e16`, the first byte after the program header.

So the code was always there. Only the first 64 bytes decided whether the file was a film or a program.

## Reading it before running it

It is an unknown binary, and I was on an ARM Mac anyway, so I did not execute it natively. I disassembled it with Capstone, then ran it inside the Unicorn emulator with every syscall stubbed: `write` goes to a buffer, `read` returns the keys I choose, and nothing touches the real system. On an x86-64 Linux machine you can `chmod +x` it and play, ideally in a throwaway VM.

The first frame it draws explains everything:

![The hidden terminal game: a Sokoban board with crates A, B, C and D and a row of letter tiles, titled RANSOMMIT](/img/thm-sq2/02-game-start.png)

It is a Sokoban. Push crates A, B, C and D onto the letter tiles so that they ascend from left to right, then read the row, crates and uncovered tiles together. The images of the game here are the program's own terminal output, rendered to PNG from the emulator.

One detail from the disassembly matters: **there is no win check**. The game never prints a flag or a success message, so there is no string to dig out and no branch to patch. The final board is the answer, and you have to actually solve the puzzle.

## Solving the Sokoban with BFS

The map is stored XOR-encoded with a key that depends on the position. I called the binary's own decode function for each of the 76 by 28 cells to get the board (uppercase is a tile, lowercase is a crate, `@` is the player):

```text
  ############
  ##BCD#FGHIJ#
  #  #      ##
  # b c#d##a #
  # #        #
  #   #@ #####
  ############
```

The board is tiny, so a breadth-first search over the player position plus the four crate positions covers everything:

```python
from collections import deque
rows = ["##BCD#FGHIJ#", "#  #      ##", "# b c#d##a #", "# #        #", "#   #@ #####"]
free = {(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c != "#"}
find = lambda ch: next((x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == ch)
start = (find("@"), tuple(find(c) for c in "abcd"))
moves = {"w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}
parent, queue, codes = {start: None}, deque([start]), {}

while queue:
    state = queue.popleft()
    (px, py), crates = state
    xs = [x for x, _ in crates]
    if all(y == 0 for _, y in crates) and xs == sorted(xs):
        row = list(rows[0])
        for name, x in zip("ABCD", xs):
            row[x] = name
        codes.setdefault("".join(row).strip("#").replace("#", "-"), state)
    for key, (dx, dy) in moves.items():
        new, nxt = (px + dx, py + dy), crates
        if new not in free:
            continue
        if new in crates:
            to = (new[0] + dx, new[1] + dy)
            if to not in free or to in crates:
                continue
            nxt = tuple(to if c == new else c for c in crates)
        if (new, nxt) not in parent:
            parent[(new, nxt)] = (state, key)
            queue.append((new, nxt))

print(len(parent), list(codes))
```

```text
14568000 ['BCA-BGHCD']
```

It takes well under a minute and about 4 GB of memory. Out of 14,568,000 reachable states, exactly one final row satisfies the rule, so there is nothing to guess. The shortest solution is 127 moves:

```text
wdwsaaasaawwdwwddsddwddsdsdsaaaaaaddwwddaaaaswwaassdaassddwddsdwdddwwaaaaaswwaassdsdddwsaawwddwdddsssaaawwaassdsdwwwddaassdddww
```

I fed those keys back into the real binary to confirm that my copy of the rules matched the game:

![The solved board: crates A, B, C and D pushed onto the letter row, which now reads BCA BGHCD](/img/thm-sq2/03-game-solved.png)

The row reads `BCA BGHCD`, and with the hyphen the code is **BCA-BGHCD**.

![TryHackMe accepting BCA-BGHCD as the correct answer](/img/thm-sq2/04-correct-answer.png)

## Two takeaways

First, a file type is a claim made by a few bytes, not a property of the whole file. MP4 readers skip `free` atoms, and an ELF loader cares only about the header and the program headers it points to, so one file can satisfy both. For triage, this means "it opens fine" is not evidence that a file is clean. List the container structure, account for every byte, and look hard at padding that is not empty.

Second, find out what a program checks before deciding how to attack it. The usual reflex with a game binary is to hunt for the flag string or patch the win condition. A quick read showed that neither exists here, which made a small solver the shortest path. Replaying the result in the original binary was also worth the extra minute, because it proved the solver and the game agreed before I submitted anything.

Room solved 100%: 1 task, 1 code.
