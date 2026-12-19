---
title: "TryHackMe Unwrap the Evidence: Magic Byte Repair and Forensics"
date: 2026-12-19T14:00:00+05:30
lastmod: 2026-12-19T14:00:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-unwrap/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - digital forensics
  - file carving
  - magic bytes
  - EXIF
  - exiftool
  - binwalk
  - steganography
  - hexedit

draft: false
description: "TryHackMe Unwrap the Evidence (Advent of Cyber 2026 Day 17): repair a corrupted JPEG's magic bytes, read EXIF with exiftool, then binwalk a hidden encrypted zip."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Unwrap the Evidence |![Unwrap the Evidence room icon](https://cdn-images.tryhackme.com/room-icons/6645aa8c024f7893371eb7ac-1796028239631)|

Unwrap the Evidence is Day 17 of TryHackMe's Advent of Cyber 2026, and it is the event's hands-on introduction to file forensics. After tracing the SSH brute-force in [Footprints in the Snow](/post/thm-room-loganalysis-aoc2026/) and the packet work in [Who Turned Out the Lights](/post/thm-room-networktrafficanalysis-aoc2026/), McSkidy recovers a single file the GET Bandits left on a grid machine. It is deliberately corrupted so nothing will open it, and the intel to restore Wareville's power is buried inside. The room is one evidence file, `grid_dump`, and the job is to bring it back to life and strip out every secret: a repair, an EXIF read, and a hidden archive.

The connection card boots a Linux desktop VM in Split View with the evidence sitting on the Desktop. There is no attack target here, it is a forensics workstation. I worked the file from a terminal on that VM. Good forensic habit, and a practical one for clean screenshots: I analysed a copy in a scratch directory and never touched the original evidence on the Desktop.

## Task 1: Introduction

The opening task sets the scene. The lights are out across Wareville, the bandits cut the power, and the one file McSkidy recovered will not open. The single prompt is a **No answer needed** acknowledgement that the machine is deployed. I started the lab machine, waited for the desktop, and marked it complete.

## Task 2: Bringing the Evidence Back to Life

A file does not announce its type through its name or extension; the real ID card is the first few bytes, the **magic bytes**. JPEG begins `FF D8 FF`, PNG `89 50 4E 47`, PDF `25 50 44 46` (`%PDF`), ZIP `50 4B 03 04` (`PK`). Corrupt those opening bytes and every program fails the signature check and refuses the file, even though the real data behind them is intact. The fix is to work out what the file truly is and restore the signature.

- **When you first run the `file` command on the evidence, what does it report?** `file` reads contents, not the name. On the tampered evidence it reports **data**, its way of saying it does not recognise the type.

```bash
  # Work on a copy, never the original evidence
cd ~/Desktop && cp grid_dump /tmp/shot/grid_dump && cd /tmp/shot
file grid_dump
  #   grid_dump: data
xxd grid_dump | head -2
  #   00000000: 0000 00e0 0010 4a46 4946 0001 0100 0000  ......JFIF......
  #   00000010: 0000 0000 ffe1 0136 4578 6966 0000 4d4d  .......6Exif..MM
```

![file reports grid_dump as data and xxd shows the first three bytes wiped to zero with a JFIF marker following](/img/thm-unwrap/01-identify.png)

- **What type of file is the evidence?** Unlike the task's worked example, the whole signature here was wiped: the first three bytes are `00 00 00`. No surviving magic bytes to match, so I read the right-hand column instead, where `JFIF` is plainly visible. `JFIF` belongs to a **JPEG**, whose full signature is `FF D8 FF`.
- **What is the full magic byte signature you restored?** For a JPEG that is **FF D8 FF**. The task repairs it in `hexedit` by typing the hex over the first bytes. I scripted the same byte-level write so the step is exact and repeatable:

```bash
  # Overwrite only the first 3 bytes, leave the rest untouched
printf '\xFF\xD8\xFF' | dd of=grid_dump bs=1 count=3 conv=notrunc status=none
file grid_dump
  #   grid_dump: JPEG image data, JFIF standard 1.01, ... 1200x924, components 3
```

![after writing FF D8 FF over the first three bytes, file now recognises grid_dump as a JPEG image](/img/thm-unwrap/02-repair.png)

- **What did the bandits name this operation?** With the signature restored the image opens. Studying the picture (a power plant and substation) the bandits left their calling card rendered right into it: **OPERATION-BLACKOUT**.

![the repaired JPEG shows an isometric power plant with the text OPERATION-BLACKOUT across the bottom](/img/thm-unwrap/05-image.png)

{{< ad >}}

## Task 3: What the File Remembers

A photo quietly records data about itself in **EXIF** metadata: when it was taken, the device, and often where. `exiftool` reads it, and asking for just the fields that matter keeps the output short.

- **What is the original date and time the photo was taken?** The `DateTimeOriginal` field gives the capture moment: **2026:12:15 03:47:22**.
- **Which city do the GPS coordinates point to?** EXIF stores the position in degrees/minutes/seconds, which maps services reject. The `-c "%.6f"` option prints clean decimals. Remember the rule: write them `latitude, longitude`, and put a minus sign in front of any West or South value.

```bash
exiftool -DateTimeOriginal -GPSPosition grid_dump
  #   Date/Time Original : 2026:12:15 03:47:22
  #   GPS Position       : 51 deg 30' 26.64" N, 0 deg 7' 40.08" W
exiftool -c "%.6f" -GPSPosition grid_dump
  #   GPS Position       : 51.507400 N, 0.127800 W
```

![exiftool shows the original capture time and GPS position in both DMS and decimal form](/img/thm-unwrap/03-exif.png)

So `51.507400 N, 0.127800 W` becomes `51.507400, -0.127800`. Dropping that into a map lands the pin on **London**.

## Task 4: The Bandits' Hidden Stash

Every file is just a stream of bytes, so a whole second file can be tucked inside an innocent-looking photo. `strings` prints readable text buried in the raw data, and `binwalk` finds the signatures of embedded files.

- **What password did you find hidden inside the file?** `strings` surfaces a note the bandits left in the image. The vault key is **bl4ck0ut**.
- **What type of file is hidden inside the image?** `binwalk` names it in the description column: a **ZIP** archive (reported encrypted, holding `orders.txt`). The leading TIFF line is just the photo's own metadata, not the hidden payload.

```bash
strings grid_dump | grep -i "vault key"
  #   GETBandits note: vault key is bl4ck0ut
binwalk grid_dump
  #   0        0x0      JPEG image data, JFIF standard 1.01
  #   30       0x1E     TIFF image data, big-endian ...
  #   600587   0x92A0B  Zip archive data, encrypted ... name: orders.txt
```

Because the archive is encrypted, `unzip` needs the password with `-P`. The key `strings` just handed us unlocks it. The warning about extra bytes at the start is normal: it is `unzip` noticing the JPEG sitting in front of the hidden archive.

```bash
unzip -o -P bl4ck0ut grid_dump
  #   warning: 600587 extra bytes at beginning or within zipfile
  #   inflating: orders.txt
cat orders.txt
  #   GET Bandits C2 server: 10.10.13.37 | disable grid lockout to restore power
```

![strings reveals the vault key, binwalk finds an encrypted zip, and unzip extracts orders.txt naming the C2 server and the grid lockout](/img/thm-unwrap/04-stash.png)

- **What is the IP address of the GET Bandits' control server?** The recovered note gives it directly: **10.10.13.37**.
- **What must be disabled to restore the power?** The same note spells it out: disable the **grid lockout** to bring Wareville's power back.

## Two takeaways

First, the extension is a label and the magic bytes are the truth. A file that `file` calls `data` is almost never junk; it is a known type with a damaged signature, and the right-hand column of an `xxd`/`strings` dump usually tells you which one (here the `JFIF` marker). Restoring three bytes turned unopenable `data` back into a readable JPEG. On a real investigation this is the difference between discarding evidence and reading it.

Second, one file can carry several layers, so do not stop at the first result. The JPEG opened to a clue in the picture, its EXIF held a time and a place, and appended after the image data sat an encrypted archive whose password was hiding in plain text a few bytes away. `file`, `xxd`/`hexedit`, `exiftool`, `strings`, `binwalk` and `unzip` each read a different layer of the same bytes, and a locked archive sitting next to a readable note is a strong hint the key is nearby.

Room solved 100%: 4 tasks, 11 answers.
