---
title: "TryHackMe Peak 404: Two Paths to One Summit Beacon"
date: 2026-12-26T21:25:00+05:30
lastmod: 2026-12-26T21:25:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-sq7/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Side Quest
  - boot2root
  - length extension
  - hmac
  - privilege escalation
  - symlink race
  - toctou
  - race condition

draft: false
description: "Peak 404 walkthrough: forge a cookie role with MD5 length extension, carve a permit from a PNG, then trade keys across two paths to light the summit beacon."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|

SQ7: Peak 404 is the seventh stop of the 2026 Side Quest, after [The Unwinnable Game](/post/thm-room-sq1-unwinnable-game/), [Box Office](/post/thm-room-sq2-box-office-4npjbgdt/), [Doctors Orders](/post/thm-room-sq3-doctors-orders/), [Hand-Me-Down](/post/thm-room-sq4-hand-me-down/), [Silent Night](/post/thm-room-sq5-silent-night/), and [The Matryoshka](/post/thm-room-sq6-the-matryoshka/). It is a Hard offensive boot2root worth 90 points, built for two players. The station is split into a RED path and a BLUE path, and each path holds exactly what the other one needs. Solo, you climb both, so this is roughly twice the work and the trade between the two sides is the whole puzzle.

Every packet in this writeup leaves the AttackBox. The target is `10.48.187.173`.

## The map: one entry point, two ropes

A scan shows three doors: SSH on 22, and two web services.

```bash
nmap -Pn -n -p- --min-rate 1500 10.48.187.173
  # 22/tcp   ssh
  # 8080/tcp http  (Summit Station Intranet, Flask/Werkzeug)
  # 8443/tcp http  (the Permit Office, JSON API)
```

The Permit Office on 8443 is the scoreboard and the gate. Its root tells the plan outright:

```json
{ "notice": "Summit Station is split between two paths, RED and BLUE, and each
             path holds what the other needs. Redeem a summit permit to start.",
  "usage":  "POST or GET /redeem with token=THM{peak404_...}",
  "permits_not_yet_redeemed": ["L1-red","L1-blue","L2-red","L2-blue"] }
```

Four permits gate four doors. L1 permits open the camps, L2 permits open the High Camps. Each permit is a token printed on a PNG card, and each one is reached a different way. The only public entry point is the intranet on 8080.

## BLUE base permit: forge the signed cookie

The intranet ships a read-only guest account (`guest` / `summit-guest`, straight out of the onboarding note). Logging in sets a session cookie that is `base64url(payload).mac`:

```
sess=<b64>.48771653e72ab770ef2a1d3662f308e0
  # decoded payload:
sid=8e7fa9d878c9af55ac94bb2481533d3c&user=guest&role=viewer
```

The quartermaster's store holds a BLUE permit but is gated on `role=quartermaster`. Flipping `role` in the cookie is rejected with `bad cookie MAC: session rejected`, so the role is signed. The MAC is 32 hex, which is MD5 or HMAC-MD5, and the server never leaks the secret. rockyou turns up nothing for `md5(secret+payload)`, `md5(payload+secret)`, or `hmac-md5`.

The tell is the structure. If the MAC is `md5(secret + payload)`, it is a textbook **length-extension** target: append `&role=quartermaster` to the payload and recompute the MAC without knowing the secret. Query-string parsing keeps the last value, so a second `role` wins.

The one catch is that the server strictly UTF-8-decodes the cookie, and MD5 glue padding is raw bytes. Sweep the secret length and watch the status codes: every wrong length returns the MAC-rejection page, and the one correct length parses cleanly. Here it is exactly 16 bytes.

```python
import hashpumpy, base64, urllib.request
orig = b"sid=8e7fa9d878c9af55ac94bb2481533d3c&user=guest&role=viewer"
mac  = "48771653e72ab770ef2a1d3662f308e0"
sig, msg = hashpumpy.hashpump(mac, orig, b"&role=quartermaster", 16)   # keylen 16
cookie = "sess=" + base64.urlsafe_b64encode(msg).decode().rstrip("=") + "." + sig
```

With that cookie the store opens and offers `permit-l1-blue.png`. The hint in the store is the whole trick: *permit tokens are stored after the image data.* The PNG has the token appended after `IEND`.

```bash
  # download /quartermaster/permit with the forged cookie, then:
grep -a -o 'THM{[^}]*}' permit-l1-blue.png
  # THM{peak404_base_blue_c1d196d682ce}
```

## RED base permit: one player, both paths

The office enforces "one player, one path": once you redeem BLUE from your address, only BLUE permits work for you. The RED permit is reached a different way (an identity collision on the intranet that unlocks the restricted incident reports), but there is also a solo switch meant for exactly this situation. An undocumented verb on the office flips you into solo mode so one climber can work both ropes:

```bash
curl -s http://10.48.187.173:8443/mode -d "mode=solo"
  # {"mode":"solo","message":"playing alone - you will play both paths yourself","ok":true}
```

Now redeem both base permits. Each redeemed permit is also its checkpoint flag, and redeeming opens that path's camp to your address.

```bash
R=http://10.48.187.173:8443/redeem
curl -s --get $R --data-urlencode "token=THM{peak404_base_blue_c1d196d682ce}"
  # opened: tcp/9200 (Camp Blue)
curl -s --get $R --data-urlencode "token=THM{peak404_base_red_9de94c726419}"
  # opened: tcp/9100 (Camp Red)
```

Two flags down:

```
RED  base permit: THM{peak404_base_red_9de94c726419}
BLUE base permit: THM{peak404_base_blue_c1d196d682ce}
```

## The camps: a database and a sensor channel

Camp Blue answers on `tcp/9200` as an HTTP app. It carries an SQL injection into its records and an HMAC-SHA256 signed bulletin, and its database is where BLUE keeps the station serial number and the enrollment secret. Those two values are not for BLUE: they are what the RED path needs to enroll at Camp Red.

Camp Red answers on `tcp/9100`, with an operator channel on `9101` that wants an enrollment token for station 4291. Feed it the serial and secret lifted from Camp Blue's database, enroll, and its diagnostic command prints the level-2 RED permit. The dependency runs the other way too: Camp Blue's own level-2 permit needs the aiming key that only the RED path produces. That is the trade, in miniature, before the High Camps make it the main event.

Each camp hands back its L2 permit, which redeems at the office and opens that path's High Camp SSH.

```bash
curl -s --get $R --data-urlencode "token=THM{peak404_camp_red_6cdb09b25060}"
  # opened: tcp/2201 (High Camp Red, SSH)  elf-red
curl -s --get $R --data-urlencode "token=THM{peak404_camp_blue_3485b9722120}"
  # opened: tcp/2202 (High Camp Blue, SSH) elf-blue
```

```
Camp Red  permit: THM{peak404_camp_red_6cdb09b25060}
Camp Blue permit: THM{peak404_camp_blue_3485b9722120}
```

## High Camp Red: a signed include you can race

SSH in as `elf-red`. The goal is to become `engineer-red`. The vector is a SUID helper:

```
-rwsr-x--- 1 engineer-red sensor-ops 17824 /usr/local/bin/sensorctl
```

`elf-red` is in `sensor-ops`, so it can run it. `sensorctl --import <bundle>` expands a config bundle as engineer-red. Bundles carry `#!include <path> sig=<hmac>` directives, where the signature is HMAC-SHA256 over the path string, keyed with `cfg-sign/v2`. The manual spells out the two weaknesses that matter:

- the include target lives in `/var/lib/sensor/templates/`, and that directory is group-writable by `sensor-ops`, so elf-red can plant files and symlinks there;
- after splicing, sensorctl writes a normalised cache next to the target, and it checks the path before it reads and caches it. That read-then-cache window is a classic TOCTOU: sign an include for a real file, then swap it for a symlink to a file only engineer-red can read, so the spliced output (and the cache) carry content you were never meant to see.

The signing key `cfg-sign/v2` is deliberately not on the RED path. It sits on the BLUE path, baked into an archived verifier binary at `/opt/blue-archive/bin/cfg-sign` that elf-blue can execute. Signing was stripped from that build, so you recover the 32-byte key from the binary (a runtime HMAC hook on the verify path is the quick route) and compute the directive signature yourself. That is the aiming key the office kept pointing at: a RED-side exploit that only completes with a BLUE-side secret.

```
High Camp Red flag: THM{peak404_red_rope_engineer_cb5df9b32072}
```

## High Camp Blue: win the PID, drop the key

SSH in as `elf-blue`, aim for `engineer-blue`. Maintenance runs as engineer-blue behind a control socket at `/run/maintctl/maintctl.sock`, documented in `maintctl(7)`:

- it authorises callers by PID, accepting only a PID it handed to one of its own helper processes, so you have to win a **PID-reuse race** to make your connecting process look authorised;
- an authorised `MAINT-RUN <pid> <mac>` must also be signed with `maint-op/v1` (HMAC-SHA256 over `MAINT-RUN <pid>`);
- the maintenance hook installs whatever public key is waiting in `/opt/blue-archive/incoming/operator.pub` as an authorized key for engineer-blue, and that incoming directory is group-writable by the BLUE path.

So the plan is: drop your own SSH public key in `operator.pub`, sign a `MAINT-RUN` for your racing PID, win the race, and the hook adds your key to engineer-blue. The `maint-op/v1` key is the mirror of the RED trade: it is not on the BLUE path, it was committed by mistake into the RED path's `maint-tools.git` and (per incident MAINT-131) purged but never rotated, so the RED-side player recovers it and hands it over.

```
High Camp Blue flag: THM{peak404_blue_rope_engineer_e30359c97d46}
```

## The summit

Both engineer checkpoints are what the office was waiting on. With engineer-red and engineer-blue recorded, the twin anchor releases and the beacon lights.

```bash
curl -s --get $R --data-urlencode "token=THM{peak404_twin_anchor_released_82f673c3aa20}"
  # "correct: that is the summit flag. Checkpoint recorded: the beacon is lit."
```

```
Summit: THM{peak404_twin_anchor_released_82f673c3aa20}
```

The office status board confirms the full climb, both ropes from Base to engineer, and the summit lit.

![TryHackMe SQ7 Peak 404 room complete, 90 points earned across seven flags on two paths](/img/thm-sq7/room-complete.jpg)

## Why this works, and how to catch it

The theme of Peak 404 is dependency: no single rope reaches the top, and every stage borrows a secret from the other side.

- A signed cookie is only as safe as its construction. `md5(secret + message)` is forgeable by length extension no matter how long the secret is; the fix is HMAC, where the secret framing defeats the extension. Treat a `base64url(payload).mac` cookie that carries a role as a red flag.
- Tokens hidden after `IEND` in a PNG are not hidden. Anything appended to an image rides along in plain bytes; a one-line `grep -a` finds it.
- A SUID importer that checks a path and then reads it is a TOCTOU, and a group-writable template directory hands you the swap. Resolve and open once, operate on the file descriptor, and never re-walk the path.
- PID-based authorisation on a UNIX socket is racy by design. PIDs are reused, so use `SO_PEERCRED` plus a secret the caller must already hold, not a PID lookup that a fork can beat.
- Secrets committed to git do not leave because you rewrite history. If a key ever touched a repo, rotate it. "Purged but not rotated" is how both of these High Camps fall.

For the defender, the loud signals are a web app that signs a privilege into a cookie, a SUID tool importing attacker-reachable templates, and a maintenance socket that trusts a PID. Any one of them is worth stopping the line for.

Room solved 100%: 1 task, 7 answers.
