---
title: "TryHackMe 0x41haz: Repair an ELF Header to Crack the Password"
date: 2026-12-19T17:40:00+05:30
lastmod: 2026-12-19T17:40:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-0x41haz/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - reverse engineering
  - ELF
  - crackme
  - objdump
  - binary analysis
  - ctf
  - linux

draft: false
description: "TryHackMe 0x41haz walkthrough: repair a corrupted ELF header byte so the binary parses, disassemble main with objdump, and read the crackme password off the stack."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|0x41haz |![0x41haz room icon](https://cdn-images.tryhackme.com/room-icons/bf2e520a18d5c0d6b15e7fb7de80d0c6.jpeg)|

0x41haz is an easy TryHackMe reversing room: a single downloadable binary, one question, "What is the password?", and a warning that there may be anti-reversing measures. The whole challenge fits in 14 KB. The anti-reversing trick turns out to be a one-byte lie in the ELF header that makes standard tools misread the file, and once that is fixed the password is sitting in plain sight inside `main`. No VM, no network target, just static analysis of the file on a workstation. I worked a copy in a scratch directory and left the original untouched.

## Identifying the broken file

The first move on any unknown binary is `file`, which reads the magic bytes rather than the extension. It comes back confused:

```bash
file sample.bin
  #   sample.bin: ELF 64-bit MSB *unknown arch 0x3e00* (SYSV)
```

"MSB" and "unknown arch 0x3e00" are the tells. A real x86-64 Linux binary is little-endian (LSB) with machine type `0x003e`. Reading the raw header shows why `file` is confused:

```bash
xxd sample.bin | head -2
  #   00000000: 7f45 4c46 0202 0100 0000 0000 0000 0000  .ELF............
  #   00000010: 0300 3e00 0100 0000 8010 0000 0000 0000  ..>.............
```

The ELF identification bytes are `7f 45 4c 46` then `02 02 01`. Byte 4 (`EI_CLASS`) is `02` = 64-bit, correct. Byte 5 (`EI_DATA`) is `02` = ELFDATA2MSB, big-endian. That is the lie. The multi-byte fields that follow are actually little-endian: at offset `0x12` the machine type reads `3e 00`, which is `0x003e` (x86-64) in little-endian, not `0x3e00`. Because the header claims big-endian, every tool byte-swaps those fields and reports garbage. The fix is a single byte: set `EI_DATA` to `01` (ELFDATA2LSB).

## Repairing the ELF header

```bash
cp sample.bin fixed.elf
python3 -c "
with open('fixed.elf','r+b') as f:
    d = bytearray(f.read())
    d[5] = 1          # EI_DATA: ELFDATA2MSB (02) -> ELFDATA2LSB (01)
    f.seek(0); f.write(d)
"
file fixed.elf
  #   fixed.elf: ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV),
  #   dynamically linked, interpreter /lib64/ld-linux-x86-64.so.2, ... stripped
```

One byte changed and the file is a normal, if stripped, x86-64 PIE executable. The anti-reversing "measure" was nothing more than a corrupted encoding flag that broke `file`, `readelf`, and any disassembler that trusts the header. Everything downstream now works.

{{< ad >}}

## Reading the logic with strings and objdump

`strings` on the binary lays out the program's dialogue but no password, so the check is in code, not a stored literal:

```bash
strings fixed.elf | grep -iE 'password|crack|done|nope|correct'
  #   Hey , Can You Crackme ?
  #   Tell Me the Password :
  #   Is it correct , I don't think so.
  #   Nope
  #   Well Done !!
```

The imports are `gets`, `strlen`, `puts`, and `exit`, which is a classic read-and-compare crackme. The binary is stripped, so there is no `main` symbol, but `main`'s address is handed to `__libc_start_main` near the entry point. Disassembling that function with `objdump -d` shows the whole check:

```text
116d:  movabs $0x6667243532404032, %rax
1177:  mov    %rax, -0x16(%rbp)          ; build expected[] on the stack
117b:  movl   $0x40265473, -0xe(%rbp)
1182:  movw   $0x4c, -0xa(%rbp)
...
11b8:  call   gets@plt                   ; read input into -0x40(%rbp)
11c4:  call   strlen@plt
11cc:  cmpl   $0xd, -0x8(%rbp)           ; length must be 13 (0xd)
11d0:  je     0x11e8
11d2:  ... puts "Nope" ; exit            ; wrong length -> out
11e8:  movl   $0x0, -0x4(%rbp)           ; i = 0
loop (11f1):
  11f6:  movzbl -0x16(%rbp,%rax), %edx   ; edx = expected[i]
  1200:  movzbl -0x40(%rbp,%rax), %eax   ; eax = input[i]
  1205:  cmpb   %al, %dl                 ; compare, byte for byte
  1207:  jne    0x120f                   ; mismatch -> "Nope" ; exit
  1209:  addl   $0x1, -0x4(%rbp)         ; i++
1228:  cmpl   -0x8(%rbp), %eax           ; i < len ?
122b:  jl     0x11f1
122d:  puts "Well Done !!"
```

The control flow is simple: input must be exactly 13 characters, then each byte of the input is compared directly against an expected buffer. There is no XOR, no arithmetic, no transform. The password is literally the expected buffer, which the program assembles on the stack with three immediate moves.

## Reconstructing the password

The buffer at `-0x16(%rbp)` is written by overlapping stores: an 8-byte `movabs`, then a 4-byte `movl` at offset +8, then a 2-byte `movw` at offset +12. Laying the little-endian bytes out in order gives the 13 characters:

```bash
python3 -c "
import struct
buf = bytearray(14)
struct.pack_into('<Q', buf, 0,  0x6667243532404032)  # movq at index 0
struct.pack_into('<I', buf, 8,  0x40265473)           # movl at index 8
struct.pack_into('<H', buf, 12, 0x004c)               # movw at index 12
pw = bytes(buf[:13])
print('bytes :', pw.hex(' '))
print('passwd:', pw.decode())
"
  #   bytes : 32 40 40 32 35 24 67 66 73 54 26 40 4c
  #   passwd: 2@@25\$gfsT&@L
```

Thirteen characters, matching the `strlen` gate. Those same bytes were visible as noise in the `strings` output (`2@@25$gf` and `sT&@` fragments) all along; without the disassembly they just looked like junk. Feeding `2@@25$gfsT&@L` to the repaired binary prints "Well Done !!", and the room wraps it in the standard flag format.

- **What is the password?** **THM{2@@25$gfsT&@L}**

## Takeaways

- A single corrupted header byte is a cheap but effective anti-reversing trick. `EI_DATA` (byte 5 of an ELF) only ever holds `01` (little-endian) or `02` (big-endian); flip it and `file`, `readelf`, and most disassemblers byte-swap every field and report an "unknown arch". When `file` says MSB and "unknown arch 0xNN00" for something that should be a normal Linux binary, suspect the encoding byte before anything else and fix it with a one-byte patch.
- Read the comparison, not the strings. The check here was a direct `cmpb` byte loop with no transform, so the expected buffer built on the stack by `movabs`/`movl`/`movw` was the password verbatim. When a crackme uses `gets`/`strlen` then a per-character compare, reconstructing the stack immediates in little-endian order hands you the answer without ever running the binary.

Room solved 100%: 1 task, 1 answer.
