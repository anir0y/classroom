---
title: "TryHackMe NTFS Analysis: MFT, USN Journal and $I30 Forensics"
date: 2026-12-22T01:45:00+05:30
lastmod: 2026-12-22T01:45:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-ntfs/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - NTFS
  - digital forensics
  - file system forensics
  - MFT
  - USN journal
  - Eric Zimmerman tools
  - FTK Imager

draft: false
description: "TryHackMe NTFS Analysis walkthrough: carve the MFT, USN journal and $I30 with FTK Imager and MFTECmd to recover a hidden flag and a delete timeline."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|NTFS Analysis |![NTFS Analysis room icon](https://cdn-images.tryhackme.com/room-icons/5e8dd9a4a45e18443162feab-1739782509523)|

NTFS Analysis is the follow up to [FAT32 Analysis](/post/thm-room-fat32analysis/) in the File System Analysis module of Advanced Endpoint Investigations. Where FAT32 handed you raw images to parse byte by byte, this room gives you a live Windows machine with the Eric Zimmerman tools and FTK Imager, and it wants you to pull artifacts off the running disk the way an analyst does on a real endpoint. The whole point is that NTFS keeps records an attacker thinks they deleted: the Master File Table remembers metadata, the USN journal remembers every rename and delete, and the $I30 index keeps slack entries for folders whose contents are long gone.

I worked the forensic tasks from the Administrator PowerShell on the lab machine, driving MFTECmd against artifacts I exported with FTK Imager, and confirmed the journal and filesystem answers directly with `fsutil` and `Get-ChildItem`. Every value below came off that disk.

## Task 3: NTFS Overview

One warm up question. NTFS is a journaling file system, so the feature it uses to keep track of the changes within the file system is **Journaling**. That journal is exactly what the second half of the room leans on.

## Task 4: NTFS Components

This task walks you through opening the live physical drive in FTK Imager (taskbar, File, Add Evidence Item, Physical Drive, first option, Finish) and browsing the NTFS metadata files under the root. The question points you at the `$UsnJrnl` file inside the `$Extend` folder and asks what the first evidence file inside it is. The USN journal stores its change records in an alternate data stream, so the first evidence file you find is the **$J** stream. Keep that name in mind, because Task 6 parses it.

## Task 5: MFT Record Analysis

This is the heart of the room. The intended workflow is to export the artifacts from the live drive with FTK Imager into a `Desktop\Evidence` folder, then parse them with MFTECmd. One trap worth calling out early: there is a stale loose `$MFT` sitting on the Desktop that is a decoy. The flag and the staged files are not in it. Export a fresh `$MFT` (and `$I30`, and the `$UsnJrnl` streams) from the live NONAME [NTFS] partition with FTK Imager, then point MFTECmd at that copy:

```powershell
cd 'C:\Users\Administrator\Desktop\EZ tools'
.\MFTECmd.exe -f '..\Evidence\$MFT' --csv ..\Evidence --csvf MFT_record.csv
```

The CSV is large (over half a million records), so I filtered it with `Select-String` and reassembled only the matching rows into a tiny CSV for `Import-Csv`, which keeps the analysis fast instead of loading the whole table into memory.

**Which column indicates the file is no longer present on the disk?** NTFS keeps a deleted file's record until the slot is reused, and MFTECmd flags that state in the **In Use** column (false means the record is still there but the file is gone).

**The network sniffer installed under Program Files** shows up as `Wireshark.exe` at `.\Program Files\Wireshark`, In Use true. The answer is **Wireshark**.

```powershell
$bx | ? FileName -match 'Wireshark|DiskWipe' | fl FileName,ParentPath,InUse,EntryNumber
```

**The anti-forensics tool in `Downloads\Tools`.** Listing that folder in the MFT shows `ChromeSetup.exe`, the FTK Imager installer, `PWF-main.zip`, `XLSViewer.exe`, and the one that matters: **DiskWipe.exe**, a disk and free space wiper, with In Use false. So the tool responsible for wiping an attacker's traces is `DiskWipe.exe`, and because In Use is false, it is no longer on the disk: the answer to whether it is still present is **nay**.

**The flag.txt record.** The MFT holds a record for `flag.txt`, and a live recursive search confirms where it lives (note that PowerShell's `where` is an alias for `Where-Object`, so use `Get-ChildItem -Recurse` for a real filesystem search, not `where /r`):

```powershell
gci c:\ -r -fo -fi flag.txt -ea 0 | %{ $_.FullName }
  # C:\tmp\secret_directory\flag.txt
gc C:\tmp\secret_directory\flag.txt
  # WelDone_You_F0und_M3
```

The parent path of the file is **.\tmp\secret_directory**, and its content is **WelDone_You_F0und_M3**.

![PowerShell reading C:\tmp\secret_directory\flag.txt and returning the flag WelDone_You_F0und_M3, with FTK Imager open behind it](/img/thm-ntfs/01-flag.jpg)

**MFT entry 584574.** Filtering the table by that entry number returns `SharpHound.ps1` from the Metasploit framework's PowerShell post module directory. The file name associated with MFT entry 584574 is **SharpHound.ps1**.

```powershell
$z | ? EntryNumber -eq 584574 | fl FileName,ParentPath,InUse
  # FileName : SharpHound.ps1
```

## Task 6: NTFS Journaling

This task parses the USN journal ($J), the running log of every change to the volume. MFTECmd parses the exported `$J` into a CSV, but you can also read the live journal with `fsutil`, which makes the rename and delete history obvious:

```powershell
fsutil usn readjournal c: csv | sls secret_code
```

**Entry 95071, the text file name before renaming.** The journal records the file at that entry being created and then renamed. Before the rename it carried the Windows default name, **New Text Document.txt**.

**The first operation performed on that file** is the creation record, **FileCreate**.

**The count of rename operations against secret_code.txt.** Filtering the journal on `secret_code.txt` shows the rename reason recorded twice (the `RenameNewName` record and its `RenameNewName | Close` companion), so the rename count is **2**.

**When secret_code.txt was deleted.** The last record for the file is a `File delete | Close`, timestamped **2025-01-15 08:10:04**. The journal shows the full life of the file: renamed into place at 08:09:43, data written at 08:09:56, deleted at 08:10:04.

![fsutil usn readjournal output filtered on secret_code showing the rename, data extend and File delete records with timestamps](/img/thm-ntfs/02-usn-journal.jpg)

## Task 7: Index Allocation Attribute ($I30)

The $I30 attribute is a directory's index of its children, and like the MFT it keeps slack entries for files and folders that were deleted. Parsing the exported `$I30` with MFTECmd reports the counts directly:

```powershell
.\MFTECmd.exe -f '..\Evidence\$I30' --csv ..\Evidence --csvf i30.csv
  # $I30 contains 4 active and 52 slack entries
```

**How many deleted files or folders are in the $I30 file?** The slack entries are the deleted ones, so the answer is **52**.

**The parent MFT entry of the nmap directory.** Reading the nmap entry out of the parsed $I30 shows its `ParentMftEntry`, the MFT record of the Metasploit folder that held it, is **512386**.

```powershell
$i = ipcsv ..\Evidence\i30.csv
$i | ? FileName -match nmap | fl FileName,ParentMftEntry,Flags
  # FileName : nmap  ParentMftEntry : 512386  Flags : IsDirectory
```

![TryHackMe NTFS Analysis room completed at 100 percent, eight tasks finished](/img/thm-ntfs/03-room-complete.jpg)

## Two takeaways

First, parse the right artifact. The decoy `$MFT` on the Desktop will burn time if you trust it, because the flag and the staged attacker tools are not in it. Export fresh copies of `$MFT`, `$I30` and the `$J` stream from the live partition with FTK Imager, and parse those. When an answer is not in the table you parsed, suspect the source before you suspect the technique.

Second, NTFS is an archive of intent. The MFT keeps a deleted record until its slot is reused, the USN journal timestamps every rename and delete, and $I30 slack remembers folders whose files are gone. DiskWipe.exe tried to clean up, secret_code.txt was renamed and deleted, and a whole tree of Metasploit tooling was removed, yet the metadata reconstructs all of it: what the tool was, when the file died, and which directory once held nmap. Knowing where each of those records lives is the difference between an attacker's cleanup working and your timeline catching it.

Room solved 100%: 8 tasks, 18 answers.
