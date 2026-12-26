---
title: "TryHackMe Silent Night: DLL Sideload to Weak-RSA TLS"
date: 2026-12-26T11:45:00+05:30
lastmod: 2026-12-26T11:45:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-sq5/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Side Quest
  - Windows
  - memory forensics
  - volatility
  - dll sideloading
  - rsa
  - tls decryption
  - rc4

draft: false
description: "Silent Night walkthrough: pull a rogue DLL from a memory image, rebuild its XOR depot token, Fermat-factor a weak RSA key to decrypt TLS, then RC4-unseal the flag."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|

SQ5: Silent Night is the fifth stop of the 2026 Side Quest, after [The Unwinnable Game](/post/thm-room-sq1-unwinnable-game/), [Box Office](/post/thm-room-sq2-box-office-4npjbgdt/), [Doctors Orders](/post/thm-room-sq3-doctors-orders/), and [Hand-Me-Down](/post/thm-room-sq4-hand-me-down/). It is a Hard, Windows forensics box worth 120 points. The story: the user `clara.frost` ran a small depot utility on her laptop in Cypher Creek, and that night it reached out to a server nobody in town can account for. You are handed a memory capture and a packet capture of that evening and asked for one flag.

There is no target to attack here. The lab machine is an analysis workbench you reach over RDP (or Split View):

```
Administrator : SilentNightP4ssw0rd
```

Both artifacts sit on the desktop:

```
C:\Users\Administrator\Desktop\artifacts\memory.mem        (5.5 GB)
C:\Users\Administrator\Desktop\artifacts\capture.pcapng     (17 MB)
```

The flag mask tells you what you are building toward: `***{***_*****_***_****_******_****_****_******}`, eight underscore-joined words. The flag comes in two halves, and getting each half is a separate problem. The tools are already staged on the desktop: Volatility3, Wireshark, CyberChef, and a Python 3.12 with `cryptography` installed.

## The program that does not belong

Start in the memory image. List processes and command lines with Volatility3:

```
python vol.py -f memory.mem windows.pslist
python vol.py -f memory.mem windows.cmdline
```

Almost everything is ordinary user and system activity. One process stands out:

```
PID 8844  PPID 2720  DepotView.exe
  C:\Users\clara.frost\AppData\Local\CypherCreek\DepotView\DepotView.exe
```

A depot viewer that lives under a per-user `AppData\Local` folder, not under `Program Files`, is exactly the kind of thing a contractor drops and nobody audits. That path is the lead.

A quick trap to avoid: the memory capture and the pcap were taken at different times (the memory is from the afternoon, the traffic is from later that night). Do not try to line them up by timestamp. The thing that ties them together is the hostname `silent-night.thm`, which you will see later in the TLS handshake.

## Half one: the sideloaded DLL and its XOR token

`DepotView.exe` loads a `VERSION.dll` from its own directory. Windows has a genuine `version.dll` in `System32`, so an attacker-supplied copy sitting next to the executable is a classic DLL search-order hijack. Compare the two: the System32 one is 24,576 bytes, the app-local one is 28,672 bytes. The larger, out-of-place copy is the rogue.

Dump the loaded module out of memory and look at it:

```
python vol.py -f memory.mem windows.dlllist --pid 8844
python vol.py -f memory.mem windows.dumpfiles --pid 8844 --dump
```

The rogue `VERSION.dll` is mapped at base `0x7fff00690000`. Reversing it (or reading its strings) shows it hooks `VerQueryValueW`, reads an environment variable named `DEPOT_SESSION`, and uses that value as a repeating XOR key over a 23-byte table baked into the file at offset `0x20B0`. The `DEPOT_SESSION` value is recoverable from the process environment in the same image: `CC7F-4E2A-91D3`.

That table XORed with the repeating session key is the "depot token", and the token is the first half of the flag. The decode is a plain repeating-key XOR:

```
python -c "import glob;d=open(glob.glob('dll/*0x7fff00690000*')[0],'rb').read();t=d[0x20B0:0x20B0+23];k=(b'CC7F-4E2A-91D3'*2)[:23];o=bytes(a^b for a,b in zip(t,k));print(t.hex());print(o)"
```

```
170b7a3d795c766d0f1c5e59306c0b0344196a042b011e
b'THM{Th3_N1ght_H@s_G0n3_'
```

So the depot token is `THM{Th3_N1ght_H@s_G0n3_`. It is not sitting decoded anywhere in the memory image; you have to rebuild it from the table and the session value. Keep the full 23-byte token, because it is reused as a cipher key in half two.

## Half two: a weak RSA key and the TLS it protects

Now the packet capture. The interesting conversation is to `192.168.1.141:443` with SNI `silent-night.thm`. In Wireshark it is TCP stream 84. Two facts make it attackable:

The negotiated cipher is `TLS_RSA_WITH_AES_128_GCM_SHA256` (`0x009c`). That is static-RSA key exchange, so the server's private key alone decrypts the session. No forward secrecy to stop you.

```
"c:\program files\Wireshark\tshark.exe" -r capture.pcapng -Y "tls.handshake.type==2 && tcp.stream==84" -T fields -e tls.handshake.ciphersuite
  0x009c
```

The server certificate is a 1024-bit self-signed cert with `e=65537`. Pull its DER out of the Certificate message:

```
"...tshark.exe" -r capture.pcapng -Y "tls.handshake.type==11 && tcp.stream==84" -T fields -e tls.handshake.certificate > cert.hex
```

A 1024-bit modulus is weak on its own, but this one is worse: the two primes are very close together, which makes it Fermat-factorable in almost no steps. Factor the modulus, rebuild the private key, and write it out as PEM:

```
python -c "from cryptography.x509 import load_der_x509_certificate as L;from cryptography.hazmat.primitives import serialization as S;from cryptography.hazmat.primitives.asymmetric import rsa;import math,itertools;h=open('cert.hex').read().replace(':','').strip();c=L(bytes.fromhex(h));pn=c.public_key().public_numbers();n=pn.n;e=pn.e;a=next(x for x in itertools.count(math.isqrt(n)+1) if math.isqrt(x*x-n)**2==x*x-n);b=math.isqrt(a*a-n);p=a-b;q=a+b;dd=pow(e,-1,(p-1)*(q-1));dp=dd%(p-1);dq=dd%(q-1);iq=pow(q,-1,p);k=rsa.RSAPrivateNumbers(p,q,dd,dp,dq,iq,rsa.RSAPublicNumbers(e,n)).private_key();open('sn.pem','wb').write(k.private_bytes(S.Encoding.PEM,S.PrivateFormat.TraditionalOpenSSL,S.NoEncryption()));print('BITS',n.bit_length(),p*q==n)"
```

```
BITS 1024 True
```

`p*q == n` confirms the factoring is correct and `sn.pem` is a working private key.

### Feeding the key to Wireshark

The obvious next step, pointing Wireshark at `sn.pem`, has one sharp edge. The classic `tls.keys_list` preference is **obsolete** in current Wireshark, and tshark silently drops it:

```
tshark: -o flag "tls.keys_list:192.168.1.141,443,http,sn.pem" specifies obsolete preference
```

If you miss that one line you will spend a long time wondering why nothing decrypts. The modern replacement is the `rsa_keys` UAT, which takes only a key file and matches it to the certificate by modulus automatically. From `cmd`, passing the inner quotes through so tshark's own argument parser keeps them, then exporting every HTTP object over the decrypted stream:

```
"...tshark.exe" -r capture.pcapng -o uat:rsa_keys:\"sn.pem\",\"\" --export-objects http,objs
```

Among the exported objects is the response to `GET /manifest/latest`:

```
{"depot": "Cypher Creek Supply Depot", "manifest": "2.3", "cipher": "rc4", "key": "depot token", "encoding": "hex", "sealed": "dc1d91063867819b6ed4940a6eba2dede7b7a87c35058190"}
```

![Decrypted TLS: the exported HTTP objects and the manifest JSON with its RC4-sealed blob](/img/thm-sq5/manifest-decrypted.jpg)

The manifest spells out the last step. The cipher is RC4, the payload is hex, and the key is described as "depot token", which is the 23-byte token you rebuilt in half one. RC4-decrypt the sealed blob with it:

```
python3 -c "
k=b'THM{Th3_N1ght_H@s_G0n3_'
ct=bytes.fromhex('dc1d91063867819b6ed4940a6eba2dede7b7a87c35058190')
S=list(range(256)); j=0
for i in range(256):
    j=(j+S[i]+k[i%len(k)])%256; S[i],S[j]=S[j],S[i]
i=j=0; o=bytearray()
for c in ct:
    i=(i+1)%256; j=(j+S[i])%256; S[i],S[j]=S[j],S[i]; o.append(c^S[(S[i]+S[j])%256])
print(bytes(o))
"
```

```
b'S1l3nt_Th1s_TiMe_Ar0unD}'
```

{{< ad >}}

## The flag

Glue the two halves together:

```
THM{Th3_N1ght_H@s_G0n3_S1l3nt_Th1s_TiMe_Ar0unD}
```

Eight words, exactly matching the `3_5_3_4_6_4_4_6` mask. It submits cleanly and the room ticks over to 100 percent.

![Silent Night room complete on TryHackMe, 120 points earned](/img/thm-sq5/room-complete.jpg)

## Why this works, and how to catch it

Three weaknesses chain into the whole flag:

- A DLL search-order hijack: `DepotView.exe` loaded `VERSION.dll` from its own writable `AppData` folder before the signed System32 copy. Applications should load system DLLs by full path, or set a safe DLL search mode, so a dropped file next to the executable can never win.
- Static-RSA TLS with a weak, short, close-prime key: a 1024-bit certificate whose primes sit next to each other falls to Fermat factoring instantly, and `TLS_RSA` with no forward secrecy means one recovered private key decrypts every captured session. Use ECDHE suites and 2048-bit or larger keys generated properly, and nothing in an old capture is recoverable later.
- A home-rolled "seal" built on repeating-key XOR and RC4 keyed by a value that itself leaks in memory: once the depot token is reconstructed, the manifest unseals in a few lines. Secrets should not be derivable from an environment variable plus a static table shipped in the binary.

For the defender, the loud signals are a process running from `AppData\Local` that loads a non-system DLL of the same name as a system one, and an outbound TLS session to an unknown host whose certificate is self-signed and short-keyed. Either one, on its own, is worth a second look.

Room solved 100%: 1 task, 1 answer.
