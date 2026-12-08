---
title: "TryHackMe Chrome: From an SMB PCAP to Saved Chrome Passwords"
date: 2026-12-09T00:15:00+05:30
lastmod: 2026-12-09T00:15:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-chrome/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - forensics
  - network forensics
  - Wireshark
  - SMB
  - DPAPI
  - hashcat
  - impacket
  - .NET
  - password recovery

draft: false
description: "TryHackMe Chrome walkthrough: carve an encrypted SMB transfer from a PCAP, crack the DPAPI master key and decrypt saved Chrome passwords from Login Data."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Chrome |![Chrome room icon](https://cdn-images.tryhackme.com/room-icons/a0f4ee76b9228435f15a4a89b0c8b9fd.png)|

Chrome is a hard forensics challenge built around one idea: "A password manager is only as strong as the password that encrypts it." You get a packet capture of something being stolen over the network and have to work out what it was. It is the same family as [Extracted](/post/thm-room-extractedroom/) (a KeePass master key carved out of a PCAP) and [Block](/post/thm-room-blockroom/) (SMB3 traffic decrypted with keys from LSASS), but this time the prize is the browser's own password store.

There is no machine to attack. The whole room is one download, `chromefiles.zip`, so everything below ran locally on files. I checked the zip against the md5 the room publishes (`cc7b7d9dc26e9a5829bc981b82a923c6`) before opening it, and the executable inside was only ever read, never run.

## Task 1: Following the exfiltration

### What went over the wire

The zip holds a single `traffic.pcapng`. The protocol hierarchy settles what kind of capture it is:

```text
  # tshark -r traffic.pcapng -q -z io,phs
frame                                    frames:4811 bytes:76188047
  ...
        nbss                             frames:2863 bytes:63766884
          smb2                           frames:2863 bytes:63766884
            data                         frames:1160 bytes:63481244

  # tshark -r traffic.pcapng -q -z conv,tcp
10.0.2.19:50166  <->  10.0.2.36:445   4730 frames  76 MB
```

Almost all 76 MB is one SMB2 session from `10.0.2.19` to a file share on `10.0.2.36`. SMB2 here is unencrypted, so Wireshark can carve the transferred files directly:

```text
  # tshark -r traffic.pcapng -q --export-objects smb,smb
%5ctransfer.exe          5.5K   (7 copies, all the same md5)
%5cencrypted_files      71.9M
%5csrvsvc / %5cwkssvc    160B   (named pipes, not files)
```

So the attacker copied a small program and one large blob. The names tell the story: `transfer.exe` did the encrypting, and `encrypted_files` is what it produced.

### Reading the key out of transfer.exe

`file` reports `PE32 executable (console) Intel 80386 Mono/.Net assembly`. A .NET binary keeps its string literals in the `#US` heap as UTF-16, so a UTF-16 string pass shows the important parts without a decompiler:

```text
PjoM95MpBdz85Kk7ewcXSLWCoAr7mRj1
lR3soZqkaWZ9ojTX
C:\Users\hadri\Downloads\files.zip
C:\Users\hadri\Downloads\encrypted_files
File encrypted and saved successfully.
```

The ASCII metadata lists `SymmetricAlgorithm`, `CreateEncryptor`, `CryptoStream`, `set_IV` and `get_UTF8`. Put together, the program reads `files.zip`, encrypts it with a key and IV taken from those two strings as UTF-8, and writes `encrypted_files`. The first string is 32 bytes (an AES-256 key) and the second is 16 bytes (an AES block-sized IV). .NET's AES defaults are CBC with PKCS7 padding, so that is what I tried first:

```python
from Cryptodome.Cipher import AES
key = b"PjoM95MpBdz85Kk7ewcXSLWCoAr7mRj1"
iv  = b"lR3soZqkaWZ9ojTX"
data = AES.new(key, AES.MODE_CBC, iv).decrypt(open("encrypted_files", "rb").read())
data = data[:-data[-1]]                      # strip PKCS7 padding
open("files.zip", "wb").write(data)          # starts with PK\x03\x04
```

The output starts with `PK\x03\x04`, so the guess was right on the first try. The recovered `files.zip` is 404 entries of a Windows user's `AppData`, and two parts of it matter:

```text
AppData/Roaming/Microsoft/Protect/S-1-5-21-3854677062-280096443-3674533662-1001/8c6b6187-8eaa-48bd-be16-98212a441580
AppData/Local/Google/Chrome/User Data/Local State
AppData/Local/Google/Chrome/User Data/Default/Login Data
```

That is the user's DPAPI master key, Chrome's `Local State` (which holds the browser's own encryption key, wrapped with DPAPI) and the `Login Data` SQLite database of saved passwords. The attacker took exactly the files needed to steal browser passwords offline.

{{< ad >}}

### Cracking the DPAPI master key

Chrome encrypts each saved password with an AES key, and that key is protected with DPAPI, which ultimately depends on the Windows user's login password. So the first password to find is the one protecting the master key.

`DPAPImk2john.py` from john-jumbo turns a master key file into a crackable hash, but the copy in Homebrew's john 1.9.0 is still Python 2 and fails with a `print` syntax error. The format is simple enough to build by hand: the master key block after the 0x80-byte header holds the version, a 16-byte salt, the PBKDF2 round count, the hash and cipher algorithm IDs and the ciphertext.

```text
ver 2  rounds 8000  hash 0x800e (SHA-512)  cipher 0x6610 (AES-256)  ciphertext 144 bytes
$DPAPImk$2*1*S-1-5-21-...-1001*aes256*sha512*8000*46bc22dbffb7cfe4cfc5895acf364a94*288*a332e98c...
```

The context `1` marks a local account, and the user's SID (from the folder name) is part of the hash. The answer mask is 7 characters, and 8000 rounds of PBKDF2-SHA512 is slow, so I filtered rockyou to 7-character words (2.5 million) before running hashcat mode 15900:

```text
  # hashcat -m 15900 mk.hash rock7.txt -O
$DPAPImk$2*1*S-1-5-21-3854677062-280096443-3674533662-1001*aes256*sha512*8000*...:bubbles
```

The first password is **bubbles**.

### Unwrapping Chrome's key and the saved logins

With the user's password, impacket's `dpapi.py` decrypts the master key:

```text
  # dpapi.py masterkey -file 8c6b6187-... -sid S-1-5-21-...-1001 -password bubbles
Decrypted key with User Key (SHA1)
Decrypted key: 0xca4387eb0a71fc0e...
```

From there it is three short steps in Python, using impacket's `DPAPI_BLOB` class:

1. Base64-decode `os_crypt.encrypted_key` from `Local State`, drop the 5-byte `DPAPI` prefix, and decrypt the blob with the master key. That gives Chrome's 32-byte AES key.
2. Read `origin_url`, `username_value` and `password_value` from the `logins` table of `Login Data`.
3. Each password starts with `v10`, followed by a 12-byte nonce, the ciphertext and a 16-byte GCM tag. Decrypt with AES-GCM.

```text
chrome key len 32
1 https://mysecuresite.thm/ Administrator Sup3rPaS$w0rd1
2 https://worksite.thm/     chrome        Sup3rSecuR3!
```

The first index is `https://mysecuresite.thm/` with the password **Sup3rPaS$w0rd1**, and the second is `https://worksite.thm/` with **Sup3rSecuR3!**.

The URL questions ask for a fully defanged URL, and the masks (`******://**************.****/`) show the brackets as asterisks. The accepted form brackets both the scheme separator and the dot: **hxxps[://]mysecuresite[.]thm/** and **hxxps[://]worksite[.]thm/**.

| Question | Answer |
|---|---|
| First password found | `bubbles` |
| URL in the first index (defanged) | `hxxps[://]mysecuresite[.]thm/` |
| Password in the first index | `Sup3rPaS$w0rd1` |
| URL in the second index (defanged) | `hxxps[://]worksite[.]thm/` |
| Password in the second index | `Sup3rSecuR3!` |

A note on the download: clicking "Download Task Files" seemed to do nothing at first, because a 72 MB file from S3 took a while to appear. I pulled a second copy through the page before the first one finished, ended up with a duplicate, and deleted it after checking that both had the published md5.

## Takeaways

1. **Hardcoded crypto in the attacker's tooling is the decryption key.** The exfiltrated archive looked opaque, but the tool that encrypted it crossed the same SMB session, and a .NET binary keeps its literals readable as UTF-16. When a capture holds encrypted data, carve every executable that travelled with it before trying anything harder.
2. **Browser password stores fall to the user's login password.** Chrome's AES key is wrapped by DPAPI, and DPAPI is keyed from the Windows password. Steal the master key file, `Local State` and `Login Data`, crack one weak password offline (here a 7-letter rockyou word), and every saved credential comes out. A strong Windows password, or a password manager with its own strong master password, is what actually protects them.

Room solved 100%: 1 task, 5 answers.
