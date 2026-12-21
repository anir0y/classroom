---
title: "TryHackMe FAT32 Analysis: Hidden and Deleted File Forensics"
date: 2026-12-21T06:09:00+05:30
lastmod: 2026-12-21T06:09:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-fat32/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - FAT32
  - digital forensics
  - file system forensics
  - timestomping
  - data recovery
  - Autopsy

draft: false
description: "TryHackMe FAT32 Analysis walkthrough: parse the FAT32 boot sector and cluster chains, then recover hidden, deleted, and timestomped files for every flag."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|FAT32 Analysis |![FAT32 Analysis room icon](https://cdn-images.tryhackme.com/room-icons/66c44fd9733427ea1181ad58-1737450564822)|

FAT32 Analysis sits in the File System Analysis module of Advanced Endpoint Investigations, and it is the kind of room that rewards reading bytes rather than clicking buttons. You get five raw disk images and a Windows Server with HxD and Autopsy, and the questions want exact offsets, exact filenames, and exact timestamps. The companion room [MBR and GPT Analysis](/post/thm-room-mbrgptanalysis/) teaches the same byte-first discipline for boot records, and the [Autopsy room](/post/thm-room-btautopsye0/) covers the GUI tool this room leans on for automated carving.

I worked the whole room from PowerShell on the lab machine, reading each image with a small FAT32 parser, because byte math gives exact answers where a hex editor invites misreads. Every value below came out of the raw image.

## Task 3: Why FAT32 still matters

Two research questions anchor the room in the real world. The malware that famously targeted the Iranian nuclear program and spread through removable media is **Stuxnet**, and the MITRE ATT&CK tactic TA0005 is **Defense Evasion**, the category that covers hiding files, clearing indicators, and timestomping, which is exactly what the later tasks exercise.

## Task 4: Reserved and FAT areas

Everything starts in the boot sector (the BIOS Parameter Block). The fields you need are bytes-per-sector (offset 0x0B), reserved sector count (0x0E), number of FATs (0x10), and sectors-per-FAT (0x24). FAT1 begins right after the reserved sectors, and FAT2 begins right after FAT1.

```powershell
  # read the BPB of FAT32_structure.001
$b=[IO.File]::ReadAllBytes('C:\FAT32_analysis\FAT32_structure.001')
$bps=$b[11]+$b[12]*256          # bytes per sector  = 512
$rsvd=$b[14]+$b[15]*256         # reserved sectors  = 6270
$spf=[BitConverter]::ToUInt32($b,36)   # sectors per FAT = 961
$fat1 = $rsvd*$bps              # 0x0030FC00
$fat2 = ($rsvd+$spf)*$bps       # 0x00387E00
```

So FAT1 lands at 0x0030FC00 and the backup **FAT2 starts at offset 00387E00** (3702272 in decimal).

The conceptual question is a trap worth dwelling on. A FAT entry is four bytes that point to the next cluster in a file's chain. The room's teaching table prints the value of an entry pointing to cluster 8 as `00 00 00 08`, big-endian and human readable. But FAT32 stores those four bytes little-endian, so HxD shows them reversed. Reading the real FAT1 confirms it:

```powershell
  # cluster 7 points to cluster 8, cluster 9 chains 9 -> 10 -> 11 -> 12
cluster 7  ->  08 00 00 00
cluster 8  ->  FF FF FF 0F
cluster 9  ->  0A 00 00 00
```

The question asks for a hypothetical file B whose chain starts at cluster F and ends at cluster 10, meaning the entry at cluster F must point to the next cluster, 0x10. Because the question says to give the value "as you would read it in the HxD editor," the answer is the little-endian byte order, **10000000**, not the big-endian 00000010 the teaching table might suggest. The room accepts only the real HxD layout.

## Task 5: The data area

The root directory is a list of 32-byte entries. Each entry carries the 8.3 short name, the attribute byte, the starting cluster (split across offsets 20 and 26), the size, and packed FAT date/time fields. Walking the root directory of the structure image finds the file whose chain starts at cluster 9:

```powershell
  # root directory entry with first cluster 9
clus=9 size=1772 short=[CAREERS TXT] name=[Careers.txt] creationTimeField=F4 84
```

The file is **Careers.txt**. The creation time field sits at offsets 14 to 15 of the entry, and here the same little-endian rule applies: the bytes read **F484** in HxD. Submitting the logical value 84F4 is rejected; the room wants the on-disk byte order.

{{< ad >}}

## Task 6: Choosing the right technique

The room catalogs a dozen analysis techniques and asks which one finds hidden files and directories. The answer is **Directory Structure and File Name Analysis**, the technique that investigates directory entries (file name, attributes, first cluster) for files flagged hidden or marked deleted. The hidden attribute is just bit 1 of the attribute byte, so a parser can surface those entries directly.

## Task 7: Hidden files and directories (T1564.001)

In FAT32_HIDDEN.001, a directory named `M@1L0v3` carries the hidden attribute, and inside it sits one hidden file. Its long name is BeMyValent1ne.txt, but the question wants the DOS short name, which is **BEMYVA~1.TXT**. The file is exactly 23 bytes, and those bytes are the flag found during automated analysis: **THM{F0uNdTh3H!Dd3nF1l3}**.

## Task 8: Timestomping (T1070.006)

Timestomping overwrites a file's timestamps to blend into a timeline. In FAT32_TIMESTOMP.001 almost every file is stamped 2025-01-07, but one stands out: INSTALL.TXT was created on 2025-01-07 yet shows a last-accessed date of 2018 and a modified date of 2021. A file cannot be accessed seven years before it was created, so INSTALL.TXT is the stomped artifact. Its **Accessed timestamp is 2018-01-10 00:00:00** (the FAT access field stores a date only, so the time reads as midnight), and the 16-byte file contains **THM{T1m3St0mp3D}**.

## Task 9: Deleted file recovery

When FAT32 deletes a file, it replaces the first byte of the directory entry's name with **E5** and frees the cluster chain, but the data stays on disk. That 0xE5 marker is the hex sequence that flags a deleted entry. In FAT32_DELETED.001 the deleted entry is `åSTRIK~1PS1`, originally CstrikePers.ps1, with its data intact at cluster 28. Reading those bytes back recovers a small PowerShell script that base64-decodes an embedded string:

```powershell
  # recover the deleted script from its starting cluster and run it
$off=$script:DATA+(28-2)*$script:CB
$txt=[Text.Encoding]::ASCII.GetString($script:B,$off,492)
Invoke-Expression $txt
  # output:
THM{r3Tr!3v3D_3v!d3nC3}
```

The script is benign (it only decodes and prints), so running it is safe, and its output is the flag: **THM{r3Tr!3v3D_3v!d3nC3}**. On a real case you would detonate anything unknown in a sandbox first.

## Task 10: The challenge

FAT32_CHALLENGE.001 rolls every skill into one image. The boot sector puts **FAT1 at offset 0020FC00**. Walking the directory tree surfaces the artifacts:

```powershell
  # the pieces that matter on the challenge image
hidden dir   Exfiltrated_data  (hidden attribute set)
  EXFIL.ZIP        size 10862 bytes
  FLAG.TXT         size 15 bytes
deleted file Reverseshell.py   (first byte 0xE5, data at cluster 18)
timestomp    Legal_Affairs_Notes.txt  (created 2025, accessed 2020)
```

![Parsed challenge image showing the hidden Exfiltrated_data directory with EXFIL.ZIP and FLAG.TXT, the deleted Reverseshell.py, and the timestomped Legal_Affairs_Notes.txt](/img/thm-fat32/02-challenge-listing.png)

The hidden directory is **Exfiltrated_data**, and the archive staged inside it, EXFIL.ZIP, is **10862 bytes**. The flag in that directory lives in FLAG.TXT. This is where reading raw bytes paid off: the 15 bytes decode to `54 48 4D 7B 44 40 74 40 33 78 66 21 6C 4C 7D`, which is **THM{D@t@3xf!lL}**. In the console font that `6C` byte (lowercase l) looks exactly like a digit 1, and submitting the wrong character gets you a rejection with no hint, so the hex is the source of truth.

The deleted file is **Reverseshell.py**, and its still-present data contains **THM{B@ckD00rF0unD}**. The file with suspicious timestamps is **Legal_Affairs_Notes.txt**, created in 2025 but accessed in 2020, and it holds **THM{D@t@g@tH3r!nG}**. Reading each flag straight from its cluster, rather than eyeballing a hex dump, kept every one of these exact.

![Terminal output showing the reverse shell flag, the timestomp candidate Legal_Affairs_Notes.txt, and FLAG.TXT decoded from its raw bytes to THM{D@t@3xf!lL}](/img/thm-fat32/01-challenge-flags.png)

![TryHackMe FAT32 Analysis room completed at 100 percent with all 11 tasks finished](/img/thm-fat32/03-room-complete.jpg)

## Two takeaways

First, FAT structures are little-endian, and the room weaponizes that against you. The teaching material shows FAT entries and the date/time fields in human-readable big-endian, but every graded answer wants the bytes in the order HxD displays them. If a byte-order answer is rejected, reverse it before assuming the analysis is wrong.

Second, deletion and timestomping change metadata, not data. A deleted file keeps its contents until the clusters are reused, a hidden file is one attribute bit away from visible, and a timestomped file still betrays itself through impossible date ordering (accessed before created). A forensic workflow that reads clusters and compares timestamps against each other recovers everything an attacker tried to bury, which is the whole point of knowing the filesystem at the byte level.

Room solved 100%: 11 tasks, 21 answers.
