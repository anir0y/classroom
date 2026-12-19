---
title: "TryHackMe MBR and GPT Analysis: Boot Record Forensics"
date: 2026-12-19T16:30:00+05:30
lastmod: 2026-12-19T16:30:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-mbrgpt/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - digital forensics
  - MBR
  - GPT
  - partition table
  - bootkit
  - UEFI
  - NTFS
  - file carving
  - PowerShell

draft: false
description: "TryHackMe MBR and GPT Analysis walkthrough: parse MBR partition tables, repair a wiped boot record, read GPT type GUIDs, and carve a hidden EFI bootkit string."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|MBR and GPT Analysis |![MBR and GPT Analysis room icon](https://cdn-images.tryhackme.com/room-icons/6645aa8c024f7893371eb7ac-1734937243624)|

MBR and GPT Analysis is a medium room in TryHackMe's Advanced Endpoint Investigations path, inside the File System Analysis module. It teaches the two partitioning schemes that sit at the very start of every disk, the Master Boot Record and the GUID Partition Table, and how an investigator reads them byte by byte to spot tampering during the boot process. The room pairs theory tasks with four hands-on cases: an intact MBR to parse, a corrupted disk whose boot record has been wiped, a GPT dump to decode, and a UEFI bootloader carrying a hidden string.

The connection card boots a Windows VM in Split View with RDP credentials (`Administrator` / `bootforensics@001`). Every sample lives under `C:\Analysis\`: a raw `MBR` dump, an `MBR_Corrupted_Disk.001` image, a `GPT` dump, and a `bootmgr.efi` file. There is no attack target, it is a forensics workstation, so I worked everything from a PowerShell prompt and read the raw bytes directly with `[IO.File]::ReadAllBytes` rather than reaching for a hex editor.

## Task 1: Introduction

The opening task frames why boot-level forensics matters. A disk is carved into logical regions, and malware that plants itself before the operating system loads is the hardest kind to find.

- **What are the separate sections on a disk known as?** A disk is divided into logical regions, each holding its own file system and data. They are called **partitions**.
- **Which type of malware infects the boot process?** Malware that hijacks the MBR or the UEFI bootloader so it runs before the OS, surviving reinstalls and evading most antivirus, is a **bootkits** family (bootkit).

## Task 2: Boot Process

Before touching a partition table it helps to know the sequence a machine runs through from power on to a loaded OS: firmware self-check, locate the boot device, hand off to the bootloader, start the kernel.

- **What is the name of the hardware diagnostic check performed during the boot process?** The firmware runs a hardware sanity check on CPU, memory, and peripherals before anything loads. That is the **Power-On-Self-Test** (POST).
- **Which firmware supports a GPT partitioning scheme?** Legacy BIOS reads the MBR, while the modern replacement reads GPT. The answer is **UEFI**.
- **Which device has the operating system to boot the system?** Once POST finishes, the firmware looks for the drive holding a loadable OS, the **bootable device**.

## Task 3: What if MBR?

The MBR is the first 512-byte sector of a disk. Its layout is fixed and worth memorising: the first 446 bytes are bootloader code, the next 64 bytes are the partition table (four 16-byte entries starting at offset `0x1BE` / 446), and the final two bytes are the signature `55 AA`. Each partition entry records a boot flag, a type byte, a 4-byte starting LBA, and a 4-byte sector count.

- **Which component of the MBR contains the details of all the partitions present on the disk?** The 64-byte region at offset 446 holding the four entries is the **partition table**.
- **What is the standard sector size of a disk in bytes?** The classic sector size, and the multiplier that turns a sector count into a byte size, is **512**.
- **Which component of the MBR is responsible for finding the bootable partition?** The first 446 bytes execute at boot and locate the active partition. That is the **bootloader code**.
- **What is the magic number inside the MBR?** The last two bytes of the sector mark a valid MBR as **55 AA**.
- **What is the maximum number of partitions MBR can support?** With only four 16-byte table entries, MBR supports **4** primary partitions.

The last question hands you the `C:\Analysis\MBR` dump and asks for the size of its second partition, rounded to the nearest GB. I parsed all four entries straight from the bytes in PowerShell. The starting LBA sits at entry offset +8 and the sector count at +12, both little-endian. The size in bytes is `sectors * 512`.

```powershell
$b = [IO.File]::ReadAllBytes('C:\Analysis\MBR')
0..3 | ForEach-Object {
    $o = 446 + $_ * 16
    '{0} boot={1:X2} type={2:X2} startLBA={3} sectors={4} GB={5}' -f `
        $_, $b[$o], $b[$o+4], `
        [BitConverter]::ToUInt32($b, $o+8), `
        [BitConverter]::ToUInt32($b, $o+12), `
        [math]::Round([BitConverter]::ToUInt32($b, $o+12) * 512 / 1e9, 2)
}
'Signature={0:X2}{1:X2}' -f $b[510], $b[511]
```

```text
0 boot=80 type=07 startLBA=2048     sectors=62910464 GB=32.21
1 boot=00 type=07 startLBA=62912512 sectors=32192512 GB=16.48
2 boot=00 type=07 startLBA=95105024 sectors=30720000 GB=15.73
3 boot=00 type=00 startLBA=0        sectors=0        GB=0
Signature=55AA
```

Partition 0 is bootable (`80`), the others are not. All three are type `07` (NTFS). The second partition, entry index 1, holds 32,192,512 sectors. At 512 bytes each that is 16,482,566,144 bytes.

![PowerShell parsing the C:\Analysis\MBR partition table: four entries with boot flag, type, starting LBA and sector count, and the 55 AA signature](/img/thm-mbrgpt/01-mbr-parse.png)

One thing to watch: the room rounds with decimal GB (10^9), not binary GiB (2^30). In GiB the second partition is 15.35, which rounds to 15 and is rejected. In decimal GB it is 16.48.

- **What is the size of the second partition in the MBR file found in C:\Analysis\MBR\ (rounded to the nearest GB)?** **16**

{{< ad >}}

## Task 4: Threats Targeting MBR

This task walks through how attackers abuse the MBR: overwriting the bootloader code to load a bootkit, corrupting the partition table or the `55 AA` signature to brick a disk (classic wiper behaviour), or hiding data in the gap between the MBR and the first partition. It is a reading task with a single **No answer needed** acknowledgement, which I marked complete.

## Task 5: MBR Tampering Case

The practical case. `C:\Analysis\MBR_Corrupted_Disk.001` is a 32 GB disk image whose boot record has been tampered with. Parsing its MBR the same way shows two deliberate corruptions: the first partition's starting LBA reads `FF FF FF FF` instead of the expected `00 08 00 00` (2048), and the signature is `FF FF` instead of `55 AA`. The sector count survived, so the partition size is still recoverable.

```powershell
$d = [IO.File]::ReadAllBytes('C:\Analysis\MBR_Corrupted_Disk.001')
$o = 446
'boot={0:X2} type={1:X2} startLBA={2} sectors={3} GB={4}' -f `
    $d[$o], $d[$o+4], [BitConverter]::ToUInt32($d, $o+8), `
    [BitConverter]::ToUInt32($d, $o+12), `
    [math]::Round([BitConverter]::ToUInt32($d, $o+12) * 512 / 1e9, 2)
'Signature={0:X2}{1:X2}' -f $d[510], $d[511]
```

```text
boot=80 type=07 startLBA=4294967295 sectors=62910464 GB=32.21
Signature=FFFF
```

There is exactly one real partition on the image, type NTFS, 62,910,464 sectors, which is 32.21 GB decimal. To confirm NTFS independently I read the first byte at the true starting LBA (sector 2048 = byte offset 1,048,576). An NTFS boot sector opens with the jump instruction `EB 52 90`, so the first byte is `EB`.

```powershell
'firstByteAtLBA2048={0:X2}' -f $d[2048 * 512]
  #   firstByteAtLBA2048=EB
```

The flag lives in the Administrator's Documents folder inside that NTFS volume. Rather than mount the image, I carved it from the file system directly. The NTFS boot sector gives bytes per sector (offset 11), sectors per cluster (offset 13), and the Master File Table cluster (offset 48). That locates `$MFT`, where small files are stored resident inside their records, and a regex scan of the MFT region pulls the flag out.

```powershell
$base = 2048 * 512
$bps  = [BitConverter]::ToUInt16($d, $base + 11)   # 512
$spc  = $d[$base + 13]                              # 8
$mft  = [BitConverter]::ToUInt64($d, $base + 48)    # 786432 (cluster)
$mftOff = $base + $mft * $spc * $bps                # 3222274048
$txt = [Text.Encoding]::ASCII.GetString($d, $mftOff, 32MB)
[regex]::Match($txt, 'THM\{[^}]+\}').Value
  #   THM{Cure_The_MBR}
```

- **How many partitions are on the disk?** **1**
- **What is the first byte at the starting LBA of the partition?** **EB**
- **What is the type of the partition?** **NTFS**
- **What is the size of the partition (rounded to the nearest GB)?** 62,910,464 sectors at 512 bytes is 32.21 GB decimal, so **32**.
- **What is the flag hidden in the Administrator's Documents folder?** **THM{Cure_The_MBR}**

## Task 6: What if GPT?

GPT replaces the MBR on UEFI systems and removes its limits. Sector 0 keeps a protective MBR for backward compatibility, sector 1 holds the GPT header (signature `EFI PART`), and the partition entry array starts at sector 2. Each entry is 128 bytes, and the first 16 bytes are the partition type GUID, stored mixed-endian: the first three groups are byte-reversed, the last two are kept as written.

The `C:\Analysis\GPT` dump lets you read the header and the entry array. I pulled the entry size from header offset +84 and decoded each type GUID with the correct byte order.

```powershell
$g = [IO.File]::ReadAllBytes('C:\Analysis\GPT')
function Guid16($o) {
    '{0:X2}{1:X2}{2:X2}{3:X2}-{4:X2}{5:X2}-{6:X2}{7:X2}-{8:X2}{9:X2}-{10:X2}{11:X2}{12:X2}{13:X2}{14:X2}{15:X2}' -f `
        $g[$o+3],$g[$o+2],$g[$o+1],$g[$o],$g[$o+5],$g[$o+4],$g[$o+7],$g[$o+6], `
        $g[$o+8],$g[$o+9],$g[$o+10],$g[$o+11],$g[$o+12],$g[$o+13],$g[$o+14],$g[$o+15]
}
$arr = 2 * 512          # entry array starts at sector 2
'PE0=' + (Guid16 $arr)
'PE1=' + (Guid16 ($arr + 128))
'PE2=' + (Guid16 ($arr + 256))
```

```text
PE0=C12A7328-F81F-11D2-BA4B-00A0C93EC93B   EFI System Partition
PE1=E3C9E316-0B5C-4DB8-817D-F92DF00215AE   Microsoft Reserved Partition
PE2=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7   Basic Data Partition
```

![PowerShell decoding the GPT entry array: three partition type GUIDs read mixed-endian, EFI System, Microsoft Reserved, and Basic Data](/img/thm-mbrgpt/03-gpt-guids.png)

- **How many partitions are supported by the GPT?** The standard entry array reserves room for **128** partitions.
- **What is the partition type GUID of the 2nd partition given in the attached GPT file?** Entry index 1, the Microsoft Reserved Partition, is **E3C9E316-0B5C-4DB8-817D-F92DF00215AE**.

## Task 7: Threats Targeting GPT

The GPT counterpart to Task 4 covers UEFI bootkits, tampering with the primary and backup GPT headers, and malicious EFI applications dropped into the EFI System Partition so they execute during the UEFI boot phase. Another reading task with a single **No answer needed** acknowledgement, marked complete.

## Task 8: UEFI Bootkit Case

The final case is `C:\Analysis\bootmgr.efi`, a PE32+ executable that an EFI bootloader lives in. On a GPT disk the bootloader sits in the EFI System Partition, the FAT volume the firmware reads first. I scanned the file's printable strings for anything an attacker might have embedded, and a base64 blob stood out among the normal PE section names.

```powershell
$e = [IO.File]::ReadAllBytes('C:\Analysis\bootmgr.efi')
$s = -join ($e[0..2047] | ForEach-Object {
    if ($_ -ge 32 -and $_ -le 126) { [char]$_ } else { "`n" } })
$b64 = [regex]::Match($s, '[A-Za-z0-9+/]{16,}={0,2}').Value
$b64
[Text.Encoding]::ASCII.GetString([Convert]::FromBase64String($b64))
```

```text
SGVsbG8sIEVGSSBCb290a210IQ==
Hello, EFI Bootkit!
```

![PowerShell reading bootmgr.efi: the PE section names and the base64 string SGVsbG8sIEVGSSBCb290a210IQ decoding to Hello, EFI Bootkit!](/img/thm-mbrgpt/04-bootkit-string.png)

- **Which partition has the bootloader in it?** On a GPT disk the UEFI bootloader lives in the **EFI System Partition**.
- **What is the malicious string embedded in the bootloader?** The decoded base64 reads **Hello, EFI Bootkit!**

## Takeaways

- The structure is the tool. An MBR is 446 bytes of bootloader code, four 16-byte partition entries at offset `0x1BE`, and a `55 AA` signature; a GPT is an `EFI PART` header with 128-entry mixed-endian type GUIDs. Once you know the offsets, a few lines of `[IO.File]::ReadAllBytes` plus `[BitConverter]` answer every question without a hex editor, and the same reads expose tampering: a wiped LBA, an `FF FF` signature, or a base64 payload hiding among PE section names.
- Mind the units. Partition sizes in this room round with decimal GB (10^9), not binary GiB (2^30). The same sector count reads as 15 GiB or 16 GB, and only the decimal value is accepted, so always state which base you used when a forensic size looks one off.

Room solved 100%: 8 tasks, 20 answers.
