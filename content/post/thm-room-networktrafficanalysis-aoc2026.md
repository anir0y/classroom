---
title: "TryHackMe Who Turned Out the Lights: Wireshark Traffic Analysis"
date: 2026-12-15T22:04:00+05:30
lastmod: 2026-12-15T22:04:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-lights/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - Wireshark
  - traffic analysis
  - packet capture
  - network forensics
  - Follow HTTP Stream
  - base64

draft: false
description: "TryHackMe Who Turned Out the Lights (Advent of Cyber 2026): use Wireshark traffic analysis and Follow HTTP Stream to trace the GET Bandits' blackout in Wareville."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Who Turned Out the Lights? |![Who Turned Out the Lights room icon](https://cdn-images.tryhackme.com/room-icons/69d514a8a643762d5700ec6f-1795450112045)|

Who Turned Out the Lights? is Day 15 of TryHackMe's Advent of Cyber 2026, and it is the event's gentle introduction to network traffic analysis with Wireshark. After the malware triage in [The Pickpocket](/post/thm-room-malwareawareness-aoc2026/) and the SOC workflow in [Neighbourhood Watch](/post/thm-room-socfundamentals-aoc2026/), McSkidy swaps her alert queue for a packet capture: the GET Bandits cut the power to Wareville, and the only record of how they did it is a file her SOC saved in the final minutes before the blackout.

The connection card starts a full graphical desktop in Split View, with Wireshark already pinned and two captures waiting in an `artefacts` folder: `training.pcapng` to practise on, and `blackout.pcapng` to work the real case. There is no AttackBox and no network target in this room, every answer lives inside those two files. The room teaches the GUI workflow (filter, Follow Stream, read a decoded header), and that is what the screenshots below show. For the repeatable commands I lean on `tshark` and `strings` from the desktop's own terminal, which is faster to drive and gives clean, quotable output, but every finding is the same one the Wireshark GUI surfaces.

## Task 1: Introduction

The opening task sets the scene: the lights are out across Wareville, McSkidy's SOC Hall is the only building still lit, and taped to her monitor is a sticky note with two reminders she scribbled during training, `http` and "follow the stream". The room's whole job is to turn those two notes into a lead.

The single prompt is a **No answer needed** acknowledgement that the lab machine has started. I clicked **Start Lab Machine**, waited for the Split View desktop to boot, and marked the task complete.

## Task 2: What Is Network Traffic

Before opening Wireshark, the task builds the mental model with three plain-language ideas, and every answer is in the prose.

- **What do we call a single "envelope" of data sent across a network?** Data is broken into small chunks, each wrapped like an envelope with a from and to address. That chunk is a **packet**.
- **What piece of information acts like the "from" and "to" address on that envelope?** Every device has one, a set of numbers that works like a postal address. It is the **IP address**.
- **What is the name for a saved recording of network traffic? (Four-letter term)** A capture file that stores every packet that crossed the network, the closest thing to CCTV footage for a network, is a **pcap**.

The mask for the second answer (`** *******`) is a two-letter word then a seven-letter word, which lands exactly on `IP address`.

## Task 3: Getting Started With Wireshark

This is the hands-on tour. Open `training.pcapng`, learn the three panes (packet list, packet details, packet bytes), and practise the three moves that carry the rest of the room: filter, Follow Stream, and reading a decoded header.

- **Which display filter shows only web (website) traffic?** Typing a protocol name into the display filter bar narrows the list to just that protocol. For web traffic the filter is **http**.
- **In the packet list, which column tells us which computer a packet was sent to?** The column that holds the address the packet was sent to is the **Destination** column (the mask is eleven characters, which fits `Destination`).

For the last two questions the capture has to be read, not recalled. With the `http` filter applied, right-clicking the first request and choosing **Follow > HTTP Stream** reassembles the whole conversation as plain text. From the desktop terminal the same response body comes out of a quick `tshark` plus `strings` pass:

```bash
  # All of the HTTP I need for Task 3, read from the training capture
cd ~/Desktop/artefacts
strings training.pcapng | grep -iE 'title>|user-agent|GET /login|authorization: basic'
  #   <title>welcome</title>
  #   <h1>welcome to the wareville town portal</h1>
  #   GET /login HTTP/1.1          (first attempt, no Authorization, rejected)
  #   GET /login HTTP/1.1          (second attempt, carries the header below)
  #   Authorization: Basic dG93bmhhbGxGdw...Z2luZ2VyYnJlYWQ=
  #   <title>Town Hall Login</title>
```

![Wireshark Follow HTTP Stream and tshark reading the training capture: page title welcome and the decoded staff login](/img/thm-lights/02-training.png)

- **Using Follow HTTP Stream on the training file, what single word appears in the page title?** The first response wraps its title in a `<title>` tag, and the word inside is **welcome**.
- **The staff login page rejects one request and accepts the next. What credentials does the accepted request use to log in?** The accepted request carries an `Authorization: Basic` header. Base64 is not encryption, it is just a transport-safe way of writing text, so one decode step gives the credentials:

```bash
strings training.pcapng | grep -i 'Authorization: Basic' | sed 's/.*Basic //' | base64 -d
  #   townhall:gingerbread
```

The answer is **townhall:gingerbread**. Wireshark actually does this decode for you the moment you expand the Authorization line in the packet details pane, which is the GUI version of the same one-liner.

## Task 4: Practical: Catching the GET Bandits

Same tools, new case. `blackout.pcapng` is the file McSkidy's SOC saved in the last minutes before the generator kicked in, and somewhere inside it are the exact requests that switched off the town. Applying the `http` filter turns a 197-packet capture into a short, readable story.

![Wireshark http filter on blackout.pcapng showing the GET /admin 401, the POST /admin/blackout, and the GET-Bandits check-in requests](/img/thm-lights/01-wireshark.png)

The packet list alone sketches the attack: a `GET /admin` that comes back **401 Unauthorized**, then a `POST /admin/blackout`, then a run of `GET /checkin?id=1..6` calls to a second host. Pulling the requests, headers, and response bodies out with one `tshark`/`strings` pass makes every answer explicit:

```bash
strings blackout.pcapng | grep -iE 'user-agent|authorization: basic|GET /|POST /|THM\{' | sort -u
  #   User-Agent: GET-Bandits/1.0
  #   User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36
  #   GET /admin HTTP/1.1
  #   POST /admin/blackout HTTP/1.1
  #   Authorization: Basic Z3JpZG9wczpibGFjazB1dA==
  #   {"flag":"THM{...}","status":"ack"}
```

![Terminal view of the blackout capture: GET-Bandits user agent, the POST /admin/blackout request, the flag in a check-in response, and the decoded gridops admin login](/img/thm-lights/03-blackout.png)

- **What User-Agent is the attacker using on their requests?** Ordinary browser traffic sends a long `Mozilla/5.0 ...` string. The bandits did not bother imitating one, so their requests carry a distinctive signature, **GET-Bandits/1.0**, repeated across every request they make. That repeated User-Agent is the single thread that tells their traffic apart from everyone else's.
- **What page did the attacker request to cut the power?** After a failed `GET /admin`, the authenticated request that actually trips the blackout is a `POST` to **/admin/blackout** (the mask `/*****/********` is a five-letter path then an eight-letter path, which fits `/admin/blackout` exactly).
- **What credentials did the attacker use to log into the Wareville Power Grid admin page?** The successful admin request carries its own `Authorization: Basic` header. Decoding it the same way as the training file:

```bash
echo -n "Z3JpZG9wczpibGFjazB1dA==" | base64 -d
  #   gridops:black0ut
```

The admin login is **gridops:black0ut** (note the zero in `black0ut`, not an `o`).

- **Following the streams, what flag did you find?** The `GET /checkin?id=6` request to the bandits' command host (`203.0.113.66:8080`, a tiny Python `BaseHTTP` server) comes back with a JSON body. Following that stream shows the reply in full:

![Follow HTTP Stream of the check-in request: the GET-Bandits user agent and the JSON response carrying the flag](/img/thm-lights/04-followstream.png)

The response is `{"flag":"THM{gr1d_g03s_d4rk_1n_w4r3v1ll3}","status":"ack"}`, so the flag is **THM{gr1d_g03s_d4rk_1n_w4r3v1ll3}**.

{{< ad >}}

## Task 5: Conclusion

The closing task is a **No answer needed** wrap-up. We opened a real capture, filtered out the noise, followed a conversation from request to response, and used one repeated signature to pick an attacker out of ordinary traffic, which is the same core loop a SOC analyst runs on day one and on day one thousand. It points onward to the [Traffic Analysis Essentials](https://tryhackme.com/room/trafficanalysisessentials) and TShark rooms for anyone who wants to go deeper. Clicking **Check** on the acknowledgement closes the room at 100%.

## Two takeaways

**Base64 in an Authorization header is not a secret, it is a speed bump.** Both the staff portal and the Power Grid admin page used HTTP Basic auth, which ships the username and password as one base64 blob on every authenticated request. Wireshark decodes it the instant you expand the Authorization line, and `base64 -d` does the same from a shell. On a real engagement this is why plaintext HTTP plus Basic auth is a finding in itself: anyone who can see the traffic, a captured pcap, a proxy, a tapped link, reads the credentials with zero cracking. The lab's `townhall:gingerbread` and `gridops:black0ut` are the authorized stand-ins for exactly that risk.

**A lazy User-Agent is a free pivot.** The attacker never disguised their tooling, so `GET-Bandits/1.0` sat in plain view on every malicious request while legitimate traffic carried a normal `Mozilla/5.0` string. Filtering or sorting on that one header separates the whole attack chain from the background noise in seconds. The same move works far beyond a CTF: custom scanners, exploit scripts, and C2 beacons routinely leave a distinctive User-Agent (or a missing one), and in traffic analysis or SIEM hunting that string is often the cheapest, highest-signal indicator you have.

Room solved 100%: 5 tasks, 11 answers.
