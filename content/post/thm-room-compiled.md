---
title: "TryHackMe Compiled: Reversing a scanf and strcmp Password Check"
date: 2026-12-09T16:39:00+05:30
lastmod: 2026-12-09T16:39:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-compiled/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - reverse engineering
  - binary analysis
  - objdump
  - strings
  - ELF
  - CTF

draft: false
description: "TryHackMe Compiled walkthrough: use strings and objdump to reverse an ELF password check, decode the scanf format and strcmp traps, and recover the password."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Compiled |![Compiled room icon](https://cdn-images.tryhackme.com/room-icons/574f66376f860a91d9e576ce1abfc135.svg)|

Compiled is an easy TryHackMe reverse engineering challenge that hands you one small ELF binary and asks a single question: what is the password? The room tagline, "Strings can only help you so far", is a fair warning. `strings` gets you close, but the real answer lives in the disassembly, where a `scanf` format string and a pair of `strcmp` calls hide the logic. If you enjoyed the static analysis in [Basic Static Analysis](/post/thm-room-staticanalysis1/) or [BasicMalwareRE](/post/thm-room-basicmalwarere/), this is the same muscle on a tiny, self-contained target.

The note in Task 1 matters: the binary will not execute on the AttackBox, so you cannot just run it and brute force the prompt. You have to read it. Everything below is static analysis done on the Mac against the downloaded file, no execution required.

## Task 1: Reverse the password check

### First look with file and strings

The task file is a 16 KB, 64-bit ELF, dynamically linked and, helpfully, not stripped.

```
  # file compiled
compiled: ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked,
  interpreter /lib64/ld-linux-x86-64.so.2, BuildID[sha1]=06dcfaf1..., not stripped
```

`strings` immediately shows the shape of the program: a prompt, two verdicts, and the libc functions behind them.

```
  # strings -n 6 compiled
strcmp
__isoc99_scanf
printf
fwrite
StringsIH
sForNoobH
Password:
DoYouEven%sCTF
Correct!
Try again!
GCC: (Debian 11.3.0-5) 11.3.0
```

So the program prints `Password: `, reads input with `scanf`, compares it with `strcmp`, and prints `Correct!` or `Try again!`. Two fragments stand out: `StringsIH` and `sForNoobH`, and the odd `DoYouEven%sCTF`. The `H` bytes bleeding onto the end of those two fragments are a giveaway that they are not standalone strings, they are immediate values packed into instructions (`H` is `0x48`, the REX prefix of the next instruction). That is exactly where `strings` stops helping and the disassembler takes over.

{{< ad >}}

### Disassembling main

`objdump -d -M intel compiled` lays out `main`. The first three instructions build a string on the stack from two 64-bit immediates and one word:

```
  # objdump -d -M intel compiled  (main, trimmed)
  movabs rax, 0x4973676e69727453    # [rbp-0x40] = "StringsI"
  movabs rdx, 0x626f6f4e726f4673    # [rbp-0x38] = "sForNoob"
  mov    word ptr [rbp-0x30], 0x73  # [rbp-0x30] = "s"
```

Decoding those little-endian immediates byte by byte gives `StringsI` + `sForNoob` + `s`, which reads **StringsIsForNoobs**. It looks like the password, and that is the point: this stack string is a decoy. It is built, then never passed to `strcmp`. The room name is literally mocking you here. Chasing it is the trap the tagline warns about.

The real flow starts at the prompt and the input read:

```
  fwrite("Password: ", ...)              # the prompt
  lea  rax, [rbp-0x20]                   # input buffer
  lea  rdi, [rip+0xe4b]  # 0x200f        # format string
  call __isoc99_scanf
```

The `scanf` format at `0x200f` is not `%s`. It is **`DoYouEven%sCTF`**. That means `scanf` matches the literal text `DoYouEven`, then captures a whitespace-delimited token with `%s` into the buffer, then tries (and fails) to match a trailing `CTF`. The failing `CTF` match does not matter, because the captured token is already stored. The practical effect: whatever you type has to start with `DoYouEven`, and only the part after it lands in the buffer that gets compared.

### The two strcmp traps

After the read, `main` calls `strcmp` against two different rodata strings. Dumping `.rodata` shows what they are:

```
  # objdump -s -j .rodata compiled  (trimmed)
 2004 "Password: "
 200f "DoYouEven%sCTF"
 201e "__dso_handle"
 202b "_init"
 2031 "Correct!"
 203a "Try again!"
```

The comparison logic is deliberately awkward:

```
  strcmp(buf, "__dso_handle")   # 0x201e
  js   win_branch               # if buf < "__dso_handle" lexically, jump
  strcmp(buf, "__dso_handle")   # again
  jle  try_again                # if buf <= "__dso_handle", fail
win_branch:
  strcmp(buf, "_init")          # 0x202b
  jne  try_again
  printf("Correct!")            # only here
```

Walking it through: you reach the win branch whenever `buf` is not equal to `__dso_handle` (either lexically less or greater). Inside the win branch, `Correct!` prints only when `buf` equals **`_init`**. Since `_init` is not equal to `__dso_handle`, feeding `_init` into the buffer reaches the win branch and passes the final check. Note that both `__dso_handle` and `_init` are ordinary compiler symbol names that the author reused as string constants, another small misdirection.

### Assembling the answer

Two facts combine into the password:

- The `scanf` format `DoYouEven%sCTF` forces the literal prefix `DoYouEven` and captures the token after it.
- The win branch requires that captured token to be `_init`.

So the full string you type at the prompt is `DoYouEven` followed by `_init`, which is **`DoYouEven_init`**. `scanf` matches `DoYouEven`, captures `_init` into the buffer, and the final `strcmp(buf, "_init")` succeeds.

The answer-format hint on the room confirms the shape: `*********_****`, nine characters, a literal underscore, four characters. `DoYouEven` is nine, `_` stays literal, `init` is four. The password **`DoYouEven_init`** was accepted.

## Takeaways

- **Treat `strings` as a map, not the destination.** It surfaced the prompt, the verdicts, and even the decoy `StringsIsForNoobs`, but the decoy string is never compared. The deciding logic (a non-trivial `scanf` format and which rodata string the win branch checks) only shows up in the disassembly. The tagline is honest: strings help you so far, then you read the code.
- **A `scanf` format can be part of the puzzle.** `DoYouEven%sCTF` is not a flag template, it is an input constraint: the literal prefix is mandatory and only the `%s` token is what gets compared. Reversing the format string and the comparison target together is what produced the full answer rather than just the `_init` fragment.

Room solved 100%: 1 task, 1 answer.
