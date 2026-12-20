---
title: "TryHackMe Casing the Joint: nmap Recon to a Port-Knock Flag"
date: 2026-12-20T23:06:00+05:30
lastmod: 2026-12-20T23:06:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-casing/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - nmap
  - port knocking
  - Advent of Cyber 2026
  - network recon
  - netcat

draft: false
description: "TryHackMe Casing the Joint (AoC 2026 Day 20): nmap the grid server, read a UDP beacon's port-knock sequence, knock to open a hidden port, and grab the flag."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Casing the Joint |![Casing the Joint room icon](https://cdn-images.tryhackme.com/room-icons/6989b1062386d3517f652edd-1795775350622)|

Casing the Joint is Day 20 of Advent of Cyber 2026, and it is a pure recon exercise: no exploit, no privilege escalation, just nmap and a careful read of what the services tell you. Techo has locked down Wareville's power-grid server, and the way back in is a hidden control channel gated behind a port knock. The whole room is about noticing the breadcrumbs that scanning leaves behind. If you want the fundamentals that make this trivial, my [Intermediate Nmap notes](/post/thm-intermediatenmap/) cover the scan flags, and the AoC recon sibling [Behind Every Door](/post/thm-room-directorybruteforcing-aoc2026/) does the same for web directories.

Everything below ran from the AttackBox against the lab target.

## Task 1: Map the grid with nmap

A default service scan is all Task 1 needs. `-sC -sV` runs the default scripts and version detection.

```bash
  # nmap -sC -sV -T4 10.X.X.X
22/tcp   open  ssh        OpenSSH 9.6p1 Ubuntu
80/tcp   open  http       nginx 1.24.0 (Ubuntu)
3000/tcp open  ppp?
8080/tcp open  http-proxy GridManager/1.6.1
```

Counting the lines gives the first answer: **4** open TCP ports. The service on 8080 identifies itself in its `Server` header and page title as GridManager, and nmap pulls the version string straight out, so the version is **1.6.1**. Ports 3000 and 8080 are the interesting ones; 3000 came back as `ppp?`, which just means nmap could not fingerprint it. That is a cue to grab the banner by hand.

![nmap scan showing four open ports, the GridManager 1.6.1 service, the Techo-Relay banner on 3000, and the UDP beacon on 40311](/img/thm-casing/01-recon-banners.png)

## Reading the Techo-relay banner on port 3000

When a port is open but nmap cannot name it, connect with netcat and read whatever it prints.

```bash
  # nc 10.X.X.X 3000
+--------------------------------------------------+
|                 Techo-Relay v3.1                 |
|  Credentials dumped from comms relay:            |
|  FLAG: THM{b4nd1t_c0mms_l3ak3d}                  |
+--------------------------------------------------+
```

The Techo-relay is a crew-only comms daemon, and it leaks a flag right in the banner: **THM{b4nd1t_c0mms_l3ak3d}**. Banner-grabbing is the single most underrated recon step; a service that volunteers a flag will also volunteer version numbers, hostnames, and hints about what else is listening.

{{< ad >}}

## The UDP beacon and the port-knock sequence

The TCP scan found everything reachable over TCP, but port knocking is usually driven over UDP, and UDP ports do not show up in a plain `-sC -sV` scan. The room's hint points at UDP 40311. A UDP service will not answer unless you send it something first, so send a byte and read the reply.

```bash
  # (echo x; sleep 3) | nc -u 10.X.X.X 40311
**** GRID RELAY BEACON ****
To open the control channel (port 1225),
knock in order: 24, 12, 2026
**** END TRANSMISSION ****
```

The beacon hands over both remaining recon answers. The knock sequence it broadcasts is **24,12,2026** (note the format: two two-digit ports and a four-digit one, which also happens to read as a date), and it tells you the control channel that will open is port **1225**.

## Knocking open the control channel on 1225

Port knocking works by sending connection attempts to a set of closed ports in the exact right order. The daemon watching the firewall log sees the sequence and briefly opens the gated port. Any tool that touches a port works; here I used three single-port nmap scans in order, then connected to 1225.

```bash
  # knock, in order
for p in 24 12 2026; do nmap -Pn --max-retries 0 -p $p 10.X.X.X; done
  # then the gate is open
  # nmap -Pn -p1225 10.X.X.X  ->  1225/tcp open
  # nc 10.X.X.X 1225
+--------------------------------------------------+
|    *** TECHO'S RELAY UNLOCKED - ACCESS OK ***    |
|   FLAG: THM{f0und_th3_w4y_1n}                    |
+--------------------------------------------------+
```

Before the knock, 1225 is filtered or closed; after the three knocks land in order, it opens just long enough to connect. The control channel greets you and prints the final flag: **THM{f0und_th3_w4y_1n}**.

![Knocking 24,12,2026 in order opens port 1225, and connecting reveals the final flag](/img/thm-casing/02-knock-flag.png)

![TryHackMe Casing the Joint room marked complete](/img/thm-casing/03-room-complete.jpg)

## Two takeaways

First, a default `nmap -sC -sV` only covers TCP, and it only covers the top 1000 ports. This room hides its whole second half behind UDP 40311, which that scan never touches. The habit worth keeping: when the TCP results feel incomplete or a service drops a hint about "frequencies" or "beacons", run a UDP scan (`nmap -sU`) or probe the specific UDP port with `nc -u`. On a real engagement, DNS, SNMP, and knock daemons all live on UDP and get missed by default.

Second, port knocking is security through obscurity, not a real access control. The sequence here was broadcast in clear text by a service anyone could query, which defeats the entire point. The reusable lesson for both offense and defense: a knock sequence is only as secret as the quietest place it is stored or transmitted, so treat any knock daemon as a speed bump, and never as the thing standing between an attacker and a sensitive port.

Room solved 100%: 2 tasks, 6 answers.
