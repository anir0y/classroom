---
title: "TryHackMe EXT Analysis: ext4 Inodes, Timestomps and Deleted Files"
date: 2026-12-23T21:42:00+05:30
lastmod: 2026-12-23T21:42:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-extanalysis/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - ext4
  - file system forensics
  - digital forensics
  - dfir
  - debugfs
  - autopsy
  - timestomping
  - inode
  - deleted file recovery
  - Advanced Endpoint Investigations

draft: false
description: "TryHackMe EXT Analysis walkthrough: parse the ext4 superblock and inode structs, then use stat, debugfs and strings to find inodes, a timestomp and a deleted flag."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|EXT Analysis |![EXT Analysis room icon](https://cdn-images.tryhackme.com/room-icons/66264cef7bba67a6bbbe7179-1736345775331)|

EXT Analysis sits in the File System Analysis part of the Advanced Endpoint Investigations module, the Linux counterpart to the [NTFS Analysis](/post/thm-room-ntfsanalysis/) and [FAT32 Analysis](/post/thm-room-fat32analysis/) rooms. The idea is the same across all three: understand the on-disk structures first, then use that knowledge to read metadata the operating system normally hides. Here that means the ext4 superblock, the inode struct, the birth time that survives a timestomp, and a deleted file whose contents still live in the free blocks.

The lab machine is an in-browser Ubuntu desktop (Split View) with the `ubuntu` user holding passwordless `sudo`. Two ext4 images are mounted: a reference partition on `/dev/loop0` (`/mnt/ext4_partition`), and an exercise partition on `/dev/loop1` (`/mnt/ext_exercises`). Autopsy and the command-line tools (`stat`, `debugfs`, `strings`) are all pre-installed. Everything below runs in a terminal on that VM.

## Task 1: Introduction and the environment

The first task just confirms the virtual environment is up. No answer is needed, so mark it complete and read on. The room opens by naming the shared building blocks of every EXT version: **superblocks** (filesystem-wide metadata), **inodes** (per-file metadata and block pointers), **block groups**, **data blocks**, and **bitmaps** that track allocation.

## Task 2: The ext4 superblock structure

The superblock is a fixed C struct, `ext4_super_block`, that starts 1024 bytes into the partition. The room shows the first members straight from the Linux kernel source:

```
  struct ext4_super_block {
  /*00*/  __le32  s_inodes_count;         /* Inodes count */
          __le32  s_blocks_count_lo;      /* Blocks count */
          __le32  s_r_blocks_count_lo;    /* Reserved blocks count */
          __le32  s_free_blocks_count_lo; /* Free blocks count */
  /*10*/  __le32  s_free_inodes_count;
          __le32  s_first_data_block;     /* First Data Block */
  ...
```

The first question asks for the member that holds the offset value to the first data block. That is the field named for exactly that: **s_first_data_block**.

The second question wants the byte offset where `s_blocks_count_lo` lives. Every `__le32` is 4 bytes and every `__le16` is 2 bytes, so you add up the sizes of the members before it. Only `s_inodes_count` (one `__le32`, 4 bytes) comes first, so `s_blocks_count_lo` starts at offset **4**.

You can confirm the block-size field the same way with a hex dump of the superblock:

```
  ubuntu@tryhackme:~$ sudo dd if=/dev/loop0 bs=1024 count=1 skip=1 | hexdump -C
```

`s_log_block_size` sits at offset `0x18`; a stored value of 2 means `2 ^ (10 + 2)` = 4096-byte blocks.

{{< ad >}}

## Task 3: Reading inode metadata

Each file points at an `ext4_inode` struct carrying mode, owner, size, the four timestamps (atime, ctime, mtime, dtime), and, in ext4, a creation time (`i_crtime`). The quickest way to read an inode for a live file is `stat`, which pulls the same struct the kernel does.

The question asks for the inode number of `/etc/passwd` on the VM:

```
  ubuntu@tryhackme:~$ stat /etc/passwd
    File: /etc/passwd
    Size: 3565        Blocks: 8          IO Block: 4096   regular file
  Device: 259,1   Inode: 10083       Links: 1
  Access: (0644/-rw-r--r--)  Uid: (0/root)   Gid: (0/root)
  Access: 2026-12-23 16:01:24.988000713 +0000
  Modify: 2024-11-28 21:52:28.724316576 +0000
  Change: 2024-11-28 21:52:28.726316580 +0000
   Birth: 2024-11-28 21:52:28.724316576 +0000
```

The inode number of `/etc/passwd` is **10083**.

![stat output showing the inode and birth time of /etc/passwd, and the timestomped 17_file.txt](/img/thm-extanalysis/02-passwd-timestomp.png)

## Task 4: Analyzing file system timestamps

ext4 keeps nanosecond precision and, unlike older filesystems, a real birth (creation) time. The task asks for the btime of `/etc/passwd`. That is the `Birth` line from the same `stat` output above:

**2024-11-28 21:52:28.724316576**

Birth time matters because it is the timestamp attackers most often forget. `touch` rewrites atime and mtime, but the crtime in the inode is left alone, which is exactly what the next two tasks lean on.

## Task 5: Autopsy and command-line forensics

This task introduces Autopsy, the GUI forensic suite, loaded against a separate image file `ext4_case.img`. The same answers come straight out of `debugfs`, the ext tool the room itself recommends alongside Autopsy, and running it against the image file is faster and reproducible. I found the image and read the inode of `normal_file.txt` and the crtime of the timestomped file directly:

```
  ubuntu@tryhackme:~$ sudo debugfs -R "stat /normal_file.txt" /home/ubuntu/ext4_case.img
  Inode: 12   Type: regular    Mode:  0777   Flags: 0x80000
  crtime: 0x677b4f31:922bd940 -- Mon Jan  6 03:34:09 2025
```

So `normal_file.txt` is inode **12**. The second question asks for the creation time of the timestomped file. In the image it is named `timestomped_file.txt` (inode 13); listing the root with `debugfs -R "ls -l /"` showed it stamped `1-Jan-2017`, but its inode crtime tells the truth:

```
  ubuntu@tryhackme:~$ sudo debugfs -R "stat /timestomped_file.txt" /home/ubuntu/ext4_case.img
   atime: 0x5868ef40:00000000 -- Sun Jan  1 12:00:00 2017
   mtime: 0x5868ef40:00000000 -- Sun Jan  1 12:00:00 2017
  crtime: 0x677b4f31:9268e208 -- Mon Jan  6 03:34:09 2025
```

atime and mtime were pushed back to 2017, but the creation time is **2025-01-06 03:34:09**. A birth time that comes after the modification time is impossible on an untouched file, which is the forensic tell that a timestomp happened.

To match the room's intended path, the same answer comes from Autopsy: add `ext4_case.img` as a data source, open the Host, select the file, and read the File Metadata tab in the bottom pane. The inode and the creation time there are identical to the `debugfs` output.

## Task 6: Practical, the timestomp and the deleted flag

The practical partition is mounted at `/mnt/ext_exercises` (device `/dev/loop1`). Twenty numbered files all share the same date except one, which is the first clue:

```
  ubuntu@tryhackme:~$ ls -la /mnt/ext_exercises
  -rw-rw-r-- 1 analyst analyst 0 Jan  9  2025 16_file.txt
  -rw-rw-r-- 1 analyst analyst 0 Jan  1  2020 17_file.txt
  -rw-rw-r-- 1 analyst analyst 0 Jan  9  2025 18_file.txt
```

`17_file.txt` claims Jan 2020 while its neighbours all read Jan 2025. `stat` on it shows the mismatch and the real birth time:

```
  ubuntu@tryhackme:~$ stat /mnt/ext_exercises/17_file.txt
  Modify: 2020-01-01 12:00:00.000000000 +0000
   Birth: 2025-01-09 02:27:53.338604519 +0000
```

The modify time was stomped to 2020, but the original creation date is **2025-01-09 02:27:53**.

The last question wants a flag hidden in a deleted file that starts with the characters `FFFFFFFFFF`. The file is gone from the directory, but on ext4 the data blocks are not wiped on delete, so the content still sits in the raw device. `strings` reads it straight off `/dev/loop1`:

```
  ubuntu@tryhackme:~$ sudo strings /dev/loop1 | grep -A6 "FFFFFFFFFF"
  FFFFFFFFFF
  XXXXXXXX
  YYYYYYYY
  TMH{sup3r-d3l3
  Ted-fil3-you-g0t
  it-nice}
```

`strings` breaks a run of text at every non-printable byte, so the flag is split across the newlines that were in the original file. Stitched back together, the flag is:

**TMH{sup3r-d3l3Ted-fil3-you-g0tit-nice}**

![Recovering the deleted flag from the raw device and reading the case image with debugfs](/img/thm-extanalysis/03-deleted-flag.png)

## Task 7: Conclusion

The final task has no answer; completing it closes the room.

![EXT Analysis completed, 7 tasks](/img/thm-extanalysis/04-room-complete.jpg)

## Takeaways

Two things from this room are worth carrying into any Linux investigation. First, **birth time is the timestamp that survives a timestomp**. A `touch` resets atime and mtime, but the ext4 inode crtime is left behind, and a crtime that is later than the mtime is a reliable sign the file was tampered with. Read it with `stat` on a live file or `debugfs -R "stat <path>"` on an image.

Second, **deleting a file on ext4 frees the blocks, it does not erase them**. The directory entry disappears, but the content lingers until something overwrites it, so `strings` or `debugfs` against the raw device recovers it. Remember that `strings` splits a run of text at any non-printable byte, so a flag with embedded newlines comes back as several lines you have to reassemble.

Room solved 100%: 7 tasks, 10 answers.
