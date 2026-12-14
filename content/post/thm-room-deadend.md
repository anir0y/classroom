---
title: "TryHackMe Dead End?: Memory and Disk Forensics to a Split Flag"
date: 2026-12-14T15:51:00+05:30
lastmod: 2026-12-14T15:51:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-deadend/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - DFIR
  - memory forensics
  - Volatility
  - FTK Imager
  - disk forensics
  - Eric Zimmerman tools
  - BAM

draft: false
description: "Dead End? TryHackMe DFIR walkthrough: Volatility3 finds a svchost reverse shell in the memory image, then FTK Imager and the BAM key rebuild the flag from the disk."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Dead End? |![Dead End? room icon](/img/thm-deadend/logo.png)|

Dead End? is a Hard DFIR room that hands you two artefacts, a memory image and a disk image, and asks you to walk the same intrusion through both. The memory half is a quick win with Volatility3, the disk half is where the room earns its difficulty: a planted binary that is already deleted, a flag split across a file and a registry value, and a base64 blob you have to glue back together. If you want the Volatility basics first, my [Volatility room walkthrough](/post/thm-room-bpvolatility/) covers the plugin syntax this room assumes you know, and the [Aurora EDR walkthrough](/post/thm-room-aurora-edr/) is a good companion for the detection side of the same story.

Two tasks, six answers, solved 100%. Here is the full path from process tree to flag.

## Task 1: the memory image and an obvious reverse shell

Task 1 gives you a 4.5 GB raw memory image (`memdump.mem`) on a Linux analysis VM with Volatility3 already on the Desktop. The first job is the process tree. The question wants the binary that gives the most apparent sign of suspicious activity, full path.

```text
  cd ~/Desktop/volatility3
  python3 vol.py -q -f ~/Desktop/RobertMemdump/memdump.mem windows.pstree
```

Reading past the usual Windows and Amazon-agent noise, one process does not belong:

```text
  PID    PPID   ImageFileName   Path
  5228   1036   svchost.exe     \Device\HarddiskVolume1\Tools\svchost.exe
                 CommandLine: "C:\Tools\svchost.exe" -e cmd.exe 10.14.74.53 6996
```

A real `svchost.exe` lives in `C:\Windows\System32` and is a child of `services.exe`. This one runs from `C:\Tools`, is a child of PID 1036, and its command line is a textbook netcat-style reverse shell: `-e cmd.exe <ip> <port>`. That is the most apparent sign of suspicious activity in the image.

The first answer is the full path of that artefact: **`C:\Tools\svchost.exe`**.

The second question points at the sibling angle: the binary above shares its parent process (PID 1036) with another binary that references a `.txt` file. Listing the children of PID 1036 shows three processes:

```text
  PPID 1036 children:
  2736  conhost.exe
  3580  notepad.exe   "C:\Windows\system32\NOTEPAD.EXE" C:\Users\Bobby\Documents\tmp\part2.txt
  5228  svchost.exe   "C:\Tools\svchost.exe" -e cmd.exe 10.14.74.53 6996
```

The malicious `svchost.exe` and a `notepad.exe` were launched from the same shell session (PID 1036). Notepad was opened against a text file, which is the `.txt` the question wants.

The second answer is **`C:\Users\Bobby\Documents\tmp\part2.txt`**. Hold on to that path, the disk half of the room comes back to it.

## Task 2: the disk image, a deleted binary, and a flag in two halves

Task 2 boots a separate Windows VM with Eric Zimmerman's tools on the Desktop and FTK Imager installed. The disk image is at `D:\Disk\Robert.dd`, a 21 GB logical NTFS image (the sidecar `Robert.dd.txt` confirms it was acquired with FTK Imager 4.7.1.2 and verifies clean). You can analyse it in place by mounting it read only.

### Mount the image

FTK Imager, File, Image Mounting, point it at `D:\Disk\Robert.dd`, Mount Type Physical and Logical, Mount Method Block Device / Read Only. The volume comes back as drive `E:`.

![FTK Imager mounting Robert.dd as drive E, read only](/img/thm-deadend/02-ftk-mount.png)

With `E:` mounted you get the whole suspect volume: `Windows`, `Users`, `Program Files`, and an out-of-place `Tools` folder that already looks like the attacker's staging area.

### Parse the MFT instead of walking the mount

Recursively walking a 21 GB block-device mount from PowerShell is painfully slow. Parsing the `$MFT` with MFTECmd is far faster and gives you every file, including deleted ones:

```text
  C:\Users\Administrator\Desktop\eztools\MFTECmd.exe -f "E:\$MFT" --csv C:\mftout --csvf mft.csv
```

That produces a 191 MB CSV with roughly 200k entries. `E:\Tools` holds a small arsenal of GitHub tool zips (`nc.exe-master`, `tcp-port-scaner-master`, `NETworkManager-main`, `windows-networking-tools-master`) plus the same `svchost.exe` reverse shell from the memory image.

{{< ad >}}

### Find the deleted binary

Question one of this task wants the binary with the most apparent sign of suspicious activity on the disk, and the answer format is a deep path: `C:\<5>\<31>\<31>\<12>\<3>\<13>.<3>`. The doubled 31-character directory is the tell of a GitHub zip extracted into itself (`reponame-master\reponame-master`), and only one folder on disk is 31 characters: `windows-networking-tools-master`.

Filtering the MFT for an `.exe` whose parent-path segment lengths are exactly `5, 31, 31, 12, 3` and whose basename is 13 characters pins it down:

```text
  Select-String -Path C:\mftout\mft.csv -Pattern ',[^,]{13}\.exe,\.exe,' |
    where parent segments == 5,31,31,12,3
  -> C:\Tools\windows-networking-tools-master\windows-networking-tools-master\LatestBuilds\x64\Autoconnector.exe
```

`Autoconnector.exe` is not part of the real Microsoft networking-tools repository (that only ships `MultipathLatencyAnalyzer`, `PrintConnectionProfiles`, and `SetNetworkCategory`). It is a planted binary, and the MFT shows `InUse=False` with a `Autoconnector.pdb:Zone.Identifier` stream nearby, so it was downloaded from the internet and then deleted. That is why a live directory listing never shows it, only the MFT does.

The first answer is **`C:\Tools\windows-networking-tools-master\windows-networking-tools-master\LatestBuilds\x64\Autoconnector.exe`**.

### Confirm it in the registry

Question two asks for the full registry path where the existence of that binary is confirmed, and the format starts with `HKEY_LOCAL_MACHINE`. For "a binary that ran, confirmed in the registry" the natural source is BAM (Background Activity Moderator), which records last-execution times per user SID under the Services key. Load the SYSTEM hive from the mounted image and query it:

```text
  reg load HKLM\RSYS "E:\Windows\System32\config\SYSTEM"
  reg query "HKLM\RSYS\ControlSet001\Services\bam\State\UserSettings\S-1-5-21-1966530601-3185510712-10604624-1008"
```

One of the values is the attacker binary:

```text
  \Device\HarddiskVolume1\Tools\windows-networking-tools-master\windows-networking-tools-master\LatestBuilds\x64\Autoconnector.exe
      REG_BINARY    D40E2F8F42A6DA01...
```

BAM records the binary under Bobby's SID, which proves it executed. The answer is the full key path, and the 44-character SID lines up exactly with the mask:

**`HKEY_LOCAL_MACHINE\SYSTEM\ControlSet001\Services\bam\State\UserSettings\S-1-5-21-1966530601-3185510712-10604624-1008`**

### Rebuild the flag from its parts

The last two questions are a small crypto puzzle. First, the content of "Part2". That is the file Task 1 pointed at, now readable on the mounted disk:

```text
  Get-Content "E:\Users\Bobby\Documents\tmp\part2.txt"
  faDB3XzJfcDF2T1R9
```

So the Part2 answer is **`faDB3XzJfcDF2T1R9`**. It is 17 characters, not valid base64 on its own (length mod 4 is 1), so it is a fragment of a larger base64 string. Decoding it offset by one character gives the tail of something familiar:

```text
  base64decode("aDB3XzJfcDF2T1R9") -> h0w_2_p1vOT}
```

That is the end of the flag ("how to pivot" in leet), which means Part1 is the missing head. A flag begins `THM{`, and `base64("THM")` is `VEhN`, so Part1 begins `VEhN`. Searching the loaded SOFTWARE hive for that string finds it hiding as a fake file-class default value:

```text
  reg load HKLM\RSW "E:\Windows\System32\config\SOFTWARE"
  reg query HKLM\RSW /s /f "VEhN"
  HKEY_LOCAL_MACHINE\RSW\Classes\svcnotes\fl.ag
      (Default)    REG_SZ    VEhNezZsNERfeTB1X2tOT3d
```

Concatenate Part1 and Part2 and decode:

```text
  echo -n "VEhNezZsNERfeTB1X2tOT3dfaDB3XzJfcDF2T1R9" | base64 -d
  THM{6l4D_y0u_kNOw_h0w_2_p1vOT}
```

The flag is **`THM{6l4D_y0u_kNOw_h0w_2_p1vOT}`**, and the segment lengths (4, 3, 4, 3, 1, 5) match the room's mask exactly. Glad you know how to pivot indeed.

## Two takeaways

First, a deleted file is still an answer. The disk binary that mattered most was gone from the live filesystem, and only the `$MFT` (plus its `Zone.Identifier` stream and the BAM key) proved it had ever existed and run. On any Hard disk-forensics room, parse the MFT before you trust a directory listing, and let the answer mask's segment lengths steer you to the exact path instead of guessing.

Second, "where is it confirmed in the registry" almost always means an execution artefact, and BAM is the cleanest one on modern Windows. `HKLM\SYSTEM\ControlSet001\Services\bam\State\UserSettings\<SID>` holds the full image path and last-run time of everything a user executed, which is both the confirmation this room wanted and a routine first stop in real incident response. When a flag is split, decode what you have, read the plaintext tail for the shape of the whole, and let the known prefix (`THM{` becomes `VEhN` in base64) tell you what to grep the hives for.

Room solved 100%: 2 tasks, 6 answers.
