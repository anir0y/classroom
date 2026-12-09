---
title: "TryHackMe Behind Every Door: Gobuster in AoC 2026 Day 8"
date: 2026-12-09T11:38:00+05:30
lastmod: 2026-12-09T11:38:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-behinddoor/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - gobuster
  - directory brute-forcing
  - content discovery
  - web enumeration
  - exposed secrets

draft: false
description: "TryHackMe Behind Every Door walkthrough (AoC 2026 Day 8): Gobuster finds a hidden /admin panel and an exposed config.env that hands over the admin password."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Behind Every Door |![Behind Every Door room icon](https://cdn-images.tryhackme.com/room-icons/62a7685ca6e7ce005d3f3afe-1795502352863)|

Behind Every Door is Day 8 of TryHackMe's Advent of Cyber 2026. Day 7 ([Home (Page) Alone](/post/thm-room-webbasics-aoc2026/)) explained how a web page is built and fetched. Today McSkidy wants to see what the Wareville Gazette's website hides behind its homepage before the GET Bandits find it, and the tool for that is Gobuster. If you want the longer version of the same skill, the [Content Discovery](/post/thm-room-contentdiscoveryx/) room covers manual, OSINT and automated discovery.

This one has a real target VM. All of the commands below ran on the TryHackMe AttackBox against the Gazette machine.

## Task 1: Starting the machine

Task 1 is the story and a "machine started" confirmation with no answer. Once the target booted, its homepage is an ordinary local newspaper: headlines, a search bar, and no link anywhere to a staff login.

![The Wareville Gazette homepage with navigation for Home, Local, Sports, Opinion and Weather, a search bar and news article cards, with no visible admin or login link](/img/thm-behinddoor/01-gazette-homepage.png)

## Task 2: What a hidden folder is

The theory task makes one point: a page that is not linked is not protected. If the server will hand `/admin/` to anyone who asks for it, the only thing keeping it "hidden" is that nobody has guessed the name yet. Tools that guess for you use a wordlist of common folder and file names (a dictionary attack) instead of trying every possible string (pure brute force), because developers reuse the same names everywhere.

The name for automatically trying thousands of candidate paths against a site is **Directory Brute-forcing**. The answer mask was `********* *************`; the hyphen in "Brute-forcing" shows up as a `*`, which is why the second word is 13 characters.

## Task 3: Brute-forcing the Wareville Gazette

### Finding the hidden folder

Gobuster's `dir` mode takes a target URL and a wordlist, requests every entry, and prints anything that does not come back as a 404:

```bash
gobuster dir -u http://MACHINE_IP -w /usr/share/wordlists/dirb/common.txt
```

![Gobuster output against the Gazette: .hta, .htaccess and .htpasswd return 403, /admin returns 301 redirecting to /admin/, index.html returns 200 and server-status returns 403](/img/thm-behinddoor/02-gobuster-common.png)

The 403s are Apache's own protected files, found but locked. `index.html` is the homepage. The one result that matters is `/admin`, a 301 redirect to `/admin/`. So the hidden admin panel is at **/admin**.

Opening it gives the Gazette staff portal, asking for a username and password:

![The Wareville Gazette Staff Portal login form with Username and Password fields and a Log In button](/img/thm-behinddoor/03-admin-login.png)

{{< ad >}}

### Finding the key

A login page without credentials is a dead end, so the second scan looks for files rather than folders. The `-x env` flag makes Gobuster try every wordlist entry a second time with `.env` appended:

```bash
gobuster dir -u http://MACHINE_IP -w /usr/share/wordlists/dirb/common.txt -x env
```

![Gobuster run with the env extension, now also listing /config.env with status 200 and size 76 alongside /admin and index.html](/img/thm-behinddoor/04-gobuster-env.png)

One new line: `/config.env` with a 200 and a size of 76 bytes. `.env` files hold settings an application reads at startup (database logins, API keys, admin passwords). They belong outside the web root. This one sits in the public folder, so the browser (or curl) serves it like any other file:

```bash
curl -s http://MACHINE_IP/config.env
  # APP_NAME=Wareville Gazette CMS
  # CMS_USERNAME=admin
  # CMS_PASSWORD=Gazette2026!
```

![curl output of config.env showing APP_NAME Wareville Gazette CMS, CMS_USERNAME admin and the CMS_PASSWORD value](/img/thm-behinddoor/05-config-env.png)

The admin password disclosed in the file is **Gazette2026!**, which fits the 12-character answer mask exactly.

### Logging in

Username `admin` and that password on the staff portal land on the CMS dashboard, with the flag in a banner across the top:

![The Wareville Gazette CMS staff dashboard logged in as admin, with a Flag Captured banner showing THM{WEBSITE_HACKED001} above the drafts, published and pending review counters](/img/thm-behinddoor/06-admin-dashboard-flag.png)

The flag is **THM{WEBSITE_HACKED001}**. The last question in the task only points to the Enumeration and Brute Force room for more practice and needs no answer.

| Question | Answer |
|---|---|
| Name for automated folder and file guessing | `Directory Brute-forcing` |
| Hidden admin panel path | `/admin` |
| Admin password in config.env | `Gazette2026!` |
| Dashboard flag | `THM{WEBSITE_HACKED001}` |

A note on how this run went: the AttackBox's Gobuster is 3.6, so the output matched the room's example almost line for line. I first submitted the three Task 3 answers with a script that picked Check buttons by position, forgetting that a correctly answered question removes its button. The indexes shifted, so one click went to the "no answer needed" question instead of the password. Nothing was marked wrong; I resubmitted the remaining two one at a time and the API confirmed all six as correct.

## Takeaways

1. **Unlinked is not the same as protected.** `/admin` was found in seconds from a stock 4,600-word list because it uses the most obvious name there is. Anything reachable on the server needs real access control; obscurity only lasts until someone runs a wordlist.
2. **Scan for files, not only folders.** The first Gobuster run found the door but not the key. Adding extensions (`-x env,bak,old,zip,txt`) is what turns up the config and backup files that leak credentials, and those are usually the more damaging finding.

Room solved 100%: 3 tasks, 6 answers.
