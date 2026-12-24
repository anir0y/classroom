---
title: "TryHackMe File Carving: Header and Footer Recovery from Disk Images"
date: 2026-12-24T18:10:00+05:30
lastmod: 2026-12-24T18:10:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-filecarve/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - file carving
  - digital forensics
  - DFIR
  - binwalk
  - foremost
  - dd
  - exiftool
  - file signatures
  - blue team

draft: false
description: "TryHackMe File Carving walkthrough: find files by their header and footer signatures and carve them out of raw disk images with dd, binwalk and foremost."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|File Carving |![File Carving room icon](https://cdn-images.tryhackme.com/room-icons/5fc2847e1bbebc03aa89fbf2-1735536272972)|

File Carving is a medium room in the File System Analysis module that teaches the one forensic skill that keeps working after the file table is gone: recovering data straight out of raw bytes. There is no VM to attack here. You get a Linux desktop with four challenge images and the tools to pull files back out of them, first by hand with a hex editor and `dd`, then automatically with `binwalk` and `foremost`. It pairs naturally with the metadata and timestamp work in my [EXT Analysis walkthrough](/post/thm-room-extanalysis/) and [NTFS Analysis walkthrough](/post/thm-room-ntfsanalysis/).

The whole room comes down to one idea. Most file formats start with a fixed sequence of bytes (a header, or "magic bytes") and many also end with a fixed sequence (a footer). If you can find the header, and find the footer, everything between them is the file, whether or not the filesystem still has a record of it.

![File Carving room completed 100 percent with the challenge terminal](/img/thm-filecarve/10-room-complete.jpg)

## Task 1: Introduction

Setup and framing only. Start the lab machine and read the brief. No answer needed, click Complete once the desktop is up. The challenge files live in `~/Desktop/Carving_Challenges`:

```
Challenge1_Manual_Carve_usb.img    512 MB
Challenge2_slack_space.img         1 GB
Challenge3_deleted_disk.img        50 MB
Carving_Capstone.dd                512 MB
```

I worked out of `~/out` so nothing landed next to the originals.

## Task 2: Basis of File Carving

This task is pure theory: file carving ignores filesystem metadata and reconstructs files from their content signatures. The two answers are both signatures you look up in a reference table (or read off a tool like `hexdump`).

**JPEG header signature:** every JPEG/JFIF file opens with `FF D8 FF E0`.

> **What is the hexadecimal signature of a JPEG file's header?**
> `FFD8FFE0`

**Windows shortcut (LNK) signature:** a `.lnk` shell link starts with a 4-byte header size `4C 00 00 00` followed by the LinkCLSID marker `01 14 02 00...`.

> **What is the file signature of an LNK file?**
> `4C00000001140200`

The point of the task is that these signatures are format properties, not filename properties. Rename a JPEG to `.txt` and the first four bytes are still `FF D8 FF E0`, which is exactly why carving beats trusting extensions.

## Task 3: Carving Tools

Another concept task, no answer to submit. It introduces the toolset the rest of the room uses:

- **binwalk** scans a blob and reports every known signature it recognises, with the decimal and hex offset of each. This is the fast way to map what is inside a raw image.
- **foremost** and **scalpel** read a configured list of header/footer pairs and extract matching files automatically into per-type folders.
- **PhotoRec** does the same interactively and is strong on media.
- A hex editor (Okteta on the lab desktop) is the manual fallback for precise, offset-to-offset carving.

## Task 4: Manual Carving

Now the hands-on half. The idea is to locate a file's start and end offsets, then slice exactly those bytes out with `dd`.

### Challenge 1: carve a PNG by offset

`binwalk` maps the image in one pass:

![binwalk reporting the PNG signature and offset inside Challenge1](/img/thm-filecarve/01-binwalk-signatures.jpg)

```
DECIMAL    HEXADECIMAL    DESCRIPTION
1069056    0x105000       PNG image, 1920 x 1080, 8-bit/color RGBA
```

So the PNG header sits at offset `1069056`. A PNG ends with the `IEND` chunk (`49 45 4E 44 AE 42 60 82`), so I searched for the footer signature:

```bash
LC_ALL=C grep -abo 'IEND' Challenge1_Manual_Carve_usb.img | head -1
1526426:IEND
```

That is the answer to the offset question. The room defines the "ending offset" as **where the footer signature begins**, not the last byte of the file, which is a format trap worth remembering: `0001526433` (last byte of `IEND...82`) and `0001526434` (end-exclusive) are both rejected.

> **What is the ending offset address of the PNG file?**
> `0001526426`

With the start offset known, `dd` carves the file. Using `iflag=skip_bytes,count_bytes` lets you pass raw byte values and keeps the copy fast:

```bash
dd if=Challenge1_Manual_Carve_usb.img of=carve.png \
   bs=1M iflag=skip_bytes,count_bytes skip=1069056 count=457378
file carve.png
carve.png: PNG image data, 1920 x 1080, 8-bit/color RGBA, non-interlaced
```

The carved image is valid, and the flag is tucked into its metadata:

```bash
exiftool carve.png | grep -i copyright
```

> **What is the flag found in the PNG file?**
> `THM{F1le_Carving_1s_FuN}`

### Challenge 2: fragmented carving and slack space

The second image holds a small image you recover and then read its metadata. The recovered picture (`full-logo-wallpaper.png`) weighs in at 31 kB per `exiftool`:

> **What is the file size of the recovered image file (in KB)?**
> `31`

There is also a file with no extension sitting in the data, and a second flag hidden in the PNG's comment field:

> **What is the name of the file with no extension?**
> `randomstuff`

> **What is the flag found inside the image file?**
> `THM{Fragm3nt_C@rv1ng}`

The lesson here is that a missing extension means nothing to a carver, and metadata fields (`Comment`, `Copyright`, `Title`) are a favourite place to stash data that a casual `file` or thumbnail check would never surface.

## Task 5: Automated Carving

Carving by hand does not scale, so this task is about letting `foremost` sweep a whole image. `Challenge3_deleted_disk.img` is an ext filesystem where the files were deleted: `fls` only shows orphaned inodes, the directory names are gone. `foremost` does not care about the filesystem at all:

```bash
foremost -i Challenge3_deleted_disk.img -o recovered
recovered/pdf/00098304.pdf  recovered/png/...  recovered/wav/...
```

The PDF recovers cleanly. Reading it with `pdftotext` shows the document's own first line is the original source path, and that is the answer the room wants. Note the trap: the recovered file is a PDF, but the "original name" embedded in the content ends in `.txt`, not `.pdf`.

> **What is the original name of the recovered PDF file?**
> `DataSyncTHM_project_phoenix.txt`

Both remaining flags come out of the recovered files, one in the PDF body, one in a recovered PNG's title:

> **What is the flag inside the recovered PDF?**
> `THM{ProjectPhoenix_123}`

> **What is the flag found in the recovered image?**
> `THM{Aut0mat3d_C@rv1ng}`

## Task 6: Carving Capstone

The capstone is `Carving_Capstone.dd`, a 512 MB ext4 image with several deleted files. `binwalk` lays out the whole thing:

![Capstone binwalk, carving and recovered flag in the challenge terminal](/img/thm-filecarve/20-capstone-terminal.jpg)

```
134483968   0x8041000    PNG image, 1920 x 1081, 8-bit/color RGBA
134946816   0x80B2000    XML document, version: "1.0"
...                       Linux EXT filesystem
```

### Carve the XML by begin and end offset

`binwalk` gives the XML start at `134946816`. XML has no fixed binary footer, so I searched for the closing tag of its root element. The document is an SVG, so the footer is `</svg>`:

```bash
LC_ALL=C grep -abo '</svg>' Carving_Capstone.dd
135012614:</svg>
```

Same convention as Task 4: the ending offset is where the footer begins.

> **Provide the beginning and ending offset of the XML file.**
> `134946816,135012614`

Carving that range and running `file` on it confirms the type:

```bash
dd if=Carving_Capstone.dd of=xml_head.bin bs=1M \
   iflag=skip_bytes,count_bytes skip=134946816 count=65804
file xml_head.bin
xml_head.bin: SVG Scalable Vector Graphics image
```

> **What type of file is the XML file?**
> `svg`

### Recover the audio and the final flag

`foremost` pulls a WAV out of the capstone. `exiftool` reports its duration:

```bash
exiftool recovered/wav/00263704.wav | grep -i duration
Duration                        : 18.29 s
```

> **What is the duration of the recovered audio file (in seconds)?**
> `18.29`

The last flag lives in the recovered PNG's `Comment` field, and it bakes a date into the value:

> **What is the flag found inside the capstone image?**
> `THM{D4t3_0f_D3l3t10n_2024-12-10}`

## Task 7: Conclusion

Wrap-up, no answer needed. Click Complete to finish the room.

## Takeaways

- **Signatures beat extensions.** A header and footer identify a file no matter what it is named or whether the filesystem still points at it. That is the entire reason carving survives deletion and renaming.
- **Know the offset convention.** This room treats the "ending offset" as the position where the footer signature starts. If your byte math is right and the answer is still rejected, re-read what offset is being asked for before assuming the lab is broken.
- **`dd` with `iflag=skip_bytes,count_bytes`** lets you carve by raw byte offsets at block speed instead of the painfully slow `bs=1`.
- **Check metadata fields.** `exiftool` on a carved image surfaced a flag in every single challenge here (`Copyright`, `Comment`, `Title`). It is where things hide.
- **Automate the sweep.** `binwalk` to map, `foremost` to bulk-recover, hex editor and `dd` only for the surgical cases.

Room solved 100%, all seven tasks, 112 points.
