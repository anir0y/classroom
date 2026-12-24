---
title: "TryHackMe Merry Christmas, Ya Filthy Animal: AoC 2026 Finale"
date: 2026-12-24T22:31:00+05:30
lastmod: 2026-12-24T22:31:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-finalstand/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber
  - AoC 2026
  - static site
  - JavaScript
  - bundle analysis
  - flag extraction
  - CTF

draft: false
description: "TryHackMe Merry Christmas, Ya Filthy Animal walkthrough: beat the AoC 2026 Day 24 peg-shooter finale, or pull the flag straight out of the game bundle with atob."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Merry Christmas, Ya Filthy Animal |![Merry Christmas, Ya Filthy Animal room icon](https://cdn-images.tryhackme.com/room-icons/6228f0d4ca8e57005149c3e3-1796212164643)|

Merry Christmas, Ya Filthy Animal is Day 24, the grand finale of Advent of Cyber 2026. There is no VM, no AttackBox, and no target IP. Instead you get a browser game called The Final Showdown: a Peggle-style peg shooter where each of the four levels revises one week of the event. Clear every board, answer the revision questions, and Techo runs out of escape routes. It closes out the same festival I covered in the [IAM Home Alone walkthrough](/post/thm-room-iam-home-alone/) (Day 23) and the [Booby-Trapped Invite walkthrough](/post/thm-room-boobytrapped-invite/) (Day 22).

This is a static-site room, which means the whole thing is a single-page app served from `static-labs.tryhackme.cloud`. That matters, because it gives you two honest ways to finish: play the game to the end, or read the flag out of the JavaScript bundle. I did both, and the second one is a nice reminder that anything a client-side app can show you, it already has.

![The Final Showdown level select, four escape routes to lock down](/img/thm-finalstand/01-final-showdown.png)

## Task 1: The Final Stand

The connection card tells you how to read the room before you touch it: no AttackBox, no VM, no RDP or SSH credentials, split screen and a direct link available. That is the signature of a static site. Clicking the green **View Site** button opens The Final Showdown with its four levels: The Phishing Pier (Week 1), The Web Portal Tunnel (Week 2), The SOC Blind Spot (Week 3), and The Cloud Uplink (Week 4).

### Playing it the intended way

Hit **Start the showdown** and you land on Level 1, a board of pegs with a cannon at the top. You aim with the mouse, the dotted line previews the first few bounces, and clicking fires the ball. Pegs light up and vanish when the ball drops off the bottom, and every second shot is a revision question: three pegs turn into labelled answers A, B and C while the rest go see-through, and you fire at the one you think is right. Get it right and it blows up the surrounding pegs, which is the fastest way to clear the board.

![Level 1 The Phishing Pier, the peg board and the warm-up shot](/img/thm-finalstand/02-phishing-pier-board.png)

There is no game over. If you run out of balls, a bonus question earns you another, so you can grind through all four boards at your own pace. Clear every peg on all four levels and the game hands you the flag.

{{< ad >}}

### Reading the flag out of the bundle

Because it is a static single-page app, the flag ships to the browser inside the JavaScript. There is no server-side check, so you can confirm the answer without playing a single shot. First pull the app's `index.html` and find the bundle it loads:

```bash
  # The static-site URL comes from the task's own staticSite config,
  # not a guess: https://static-labs.tryhackme.cloud/apps/aoc-26-day-24-finale
base=https://static-labs.tryhackme.cloud/apps/aoc-26-day-24-finale
curl -s "$base/" | grep -oE 'assets/[^"]+\.js'
  # assets/index-CV5s2a4c.js
```

Then grab the bundle and look for anything flag-shaped. The React production build is full of noise (its internal fiber `flags` bitmask throws off a naive grep), so I searched for base64 tokens and short-circuited straight to the one that decodes to printable text:

```bash
curl -s "$base/assets/index-CV5s2a4c.js" | \
  grep -oE '"[A-Za-z0-9+/]{24,}={0,2}"' | sort -u
  # ...
  # "VEhNe0EwQ18yMDI2X0MwbXBsM3QzfQ=="
```

That string starts with `VEhN`, which is `THM` in base64, so it is worth a look. The context around it in the bundle makes the intent obvious:

```javascript
const LH="VEhNe0EwQ18yMDI2X0MwbXBsM3QzfQ==";
function NH(){return atob(LH)}
```

`atob` is the browser's built-in base64 decode, so the app simply un-base64s a constant to reveal the flag on completion. Decode it yourself:

```bash
echo "VEhNe0EwQ18yMDI2X0MwbXBsM3QzfQ==" | base64 -d
  # THM{A0C_2026_C0mpl3t3}
```

The flag is **`THM{A0C_2026_C0mpl3t3}`**. The answer format hint, `***{***_****_********}`, lines up exactly: `THM` is 3, `A0C` is 3, `2026` is 4, and `C0mpl3t3` is 8. Paste it into the answer box, click Check, and that is Advent of Cyber 2026 done.

![Room complete, 1 task and 1 answer, 100 percent](/img/thm-finalstand/03-room-complete.png)

## Two takeaways

**A static site has no secrets from its own client.** When a room boots with no VM and a direct link, the app and everything it will ever show you is already sitting in your browser. Base64 is encoding, not encryption, and `atob` in the source is a dead giveaway: decoding it is a copy-paste, not a crack. The same habit (read `index.html`, find the bundle, grep it) solves a surprising number of these in-browser CTF labs.

**Grep for the signal, not the word.** A minified React bundle is a megabyte of machinery, and searching for `flag` returns hundreds of framework internals. Searching instead for the shape you expect (a quoted base64 run that decodes to `THM{`) cuts straight through the noise. Knowing what your target looks like at the byte level beats keyword hunting every time.

Room solved 100%: 1 task, 1 answer.
