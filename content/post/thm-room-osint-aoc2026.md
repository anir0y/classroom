---
title: "TryHackMe Open House: OSINT Recon in AoC 2026 Day 5"
date: 2026-12-06T04:17:00+05:30
lastmod: 2026-12-06T04:17:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-openhouse/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - osint
  - recon
  - robots.txt
  - exiftool
  - metadata
  - phishing

draft: false
description: "TryHackMe Open House walkthrough: Advent of Cyber 2026 Day 5 OSINT recon, from robots.txt to PDF metadata in exiftool to the staff member behind a username."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Open House |![Open House room icon](https://cdn-images.tryhackme.com/room-icons/66a0fc10eedec6c761912ac0-1795191642499)|

Open House is Day 5 of Advent of Cyber 2026, an easy OSINT room that answers the question Day 3 left hanging: how did every phishing email in Wareville know so much about its target? Nobody was hacked. The town's newspaper, the Wareville Gazette, simply published everything an attacker needed, and the room walks you through finding it the way they would. Day 3's phishing side is in my [Gone Phishing walkthrough](/post/thm-room-phishing-aoc2026/), and Day 4 was the Linux command line in [/home Alone](/post/thm-room-linuxcli-aoc2026/).

Three questions, one target website, and a chain of three small public leaks that add up to a ready-made phishing email.

## Task 1: Everybody Got the Same Email

Story setup. Every resident of Wareville got a phishing email, and every one was personalised: the baker's named her bakery, the harbourmaster's named his boat. McSkidy suspects the bandits never broke in at all. The task starts the Lab Machine (the Gazette's web server) and the AttackBox. No answer needed, Mark as complete.

## Task 2: Looking Up Wareville

OSINT, Open Source Intelligence, is information that is out in the open and free to read: staff pages, public profiles, documents a site serves to anyone. No exploit, no password, and the target never knows you looked. Every command below ran from the AttackBox terminal against the Gazette.

### The page nobody linked to

`robots.txt` sits at the root of most sites and asks search engines to skip certain paths. It is public, and "please don't index this" is not access control. It often reads as a list of the pages the owner would rather you did not see.

```bash
T=<gazette-ip>
curl -s http://$T/robots.txt
  # User-agent: *
  # Allow: /
  # Disallow: /archive/
curl -s http://$T/ | grep -io 'href="[^"]*"' | sort -u
  # /  /assets/style.css  /council.html  /harbour.html  /notices.html  /staff.html
```

![curl output of robots.txt with Disallow /archive/ and the homepage links, none of which point to /archive/](/img/thm-openhouse/01-robots-txt.png)

The file that tells search engines which pages to skip is **robots.txt**. Grabbing every `href` on the front page confirms the point the room is making: `/archive/` is not linked from anywhere public. It was never hidden, just never linked.

### What the archive holds

Visiting `/archive/` loads fine. It is a "Contributor Archive", an internal newsdesk reference that maps each byline handle to a real person with a short bio, plus a filed annual report PDF.

```bash
curl -s http://$T/archive/ | sed 's/<[^>]*>//g' | grep -v '^\s*$'
  # Contributor Archive
  # Internal reference for the newsdesk. Byline handles are used in the copy
  # system and on filed documents. Not linked from the public site.
  # mholloway   Marguerite Holloway ... lives on the harbour road.
  # jfrostwood  Jamie Frostwood ... Keen sea swimmer, reluctant cyclist.
  # pdanniston  Priya Danniston ... harbour and the fishing fleet.
  # amarchetti  Ade Marchetti ... compiles the annual circulation figures.
  # href="/archive/WarevilleGazetteAnnualReport2025.pdf"
```

![The unlinked Gazette contributor archive listing four byline handles with bios and the annual report PDF link](/img/thm-openhouse/02-archive-page.png)

Notice what is already here before touching the PDF: four usernames, four real names, where one person lives, and hobbies. That bio text is phishing pretext material on its own.

{{< ad >}}

### The report that talks too much

Documents carry metadata the reader never sees: the program that made them, timestamps, and very often the login name of whoever wrote them. `exiftool` reads it.

```bash
cd ~/Downloads
wget -q http://$T/archive/WarevilleGazetteAnnualReport2025.pdf
exiftool WarevilleGazetteAnnualReport2025.pdf
  # Author     : jfrostwood
  # Creator    : Microsoft Word
  # Subject    : Circulation and readership review
  # Title      : The Wareville Gazette - Annual Report 2025
```

![exiftool output for the Gazette annual report PDF showing Author jfrostwood and Subject Circulation and readership review](/img/thm-openhouse/03-exiftool-author.png)

The username stored in the report's metadata is **jfrostwood**. The answer mask is ten characters, which on its own fits three of the four handles (`jfrostwood`, `pdanniston`, `amarchetti`), so the metadata really is the only way to pick.

There is also a small trap worth calling out. The archive says Ade Marchetti "compiles the annual circulation figures", and the PDF's own Subject is "Circulation and readership review". If you guessed the author from context, you would answer `amarchetti`. The metadata says otherwise: whoever filed the document did it from Jamie's account. Trust the artifact, not the narrative.

### One name, everywhere

People reuse a handle for years across sites, so one username found in one place becomes a thread to pull (Sherlock and WhatsMyName automate that across hundreds of sites). Here the pivot is local: `jfrostwood` sits on the archive page next to Jamie Frostwood's name and bio. The public staff page then supplies role and email:

```bash
curl -s http://$T/staff.html | sed 's/<[^>]*>/ /g' | tr -s ' ' | grep -v '^\s*$'
  # Marguerite Holloway  Editor              marguerite.holloway@gazette.thm
  # Jamie Frostwood      Features Editor     jamie.frostwood@gazette.thm
  # Priya Danniston      Harbour Correspondent priya.danniston@gazette.thm
  # Ade Marchetti        Business Desk       ade.marchetti@gazette.thm
  # Tomas Bell           Photography         tomas.bell@gazette.thm
  # Nell Okonkwo         Subscriptions       nell.okonkwo@gazette.thm
```

![The public Our Team page listing Gazette staff names, roles and firstname.lastname email addresses](/img/thm-openhouse/04-staff-page.png)

The username belongs to **Jamie Frostwood**, the Features Editor. The mask `***** *********` again fits two people (Jamie Frostwood and Priya Danniston are both 5 and 9 letters), so the chain has to be followed, not pattern-matched.

Put the three leaks together and the phishing email writes itself: `jamie.frostwood@gazette.thm`, a features editor who covers the harbour redevelopment and winter markets, swims in the sea, and hates cycling. Even the address format alone (`firstname.lastname@gazette.thm`) lets an attacker reach anyone in the building.

## Task 3: What the Town Gave Away

The wrap-up. Nobody did anything reckless: a newspaper published a staff page, someone uploaded an old report, someone kept a username since school. Each decision was reasonable alone; together they built the attack. There is no patch for this, only knowing what you publish and stripping metadata before you do. No answer needed; the room suggests OhSINT as a follow-up.

A practical note on how I ran it: the Mac had no route to the AttackBox for SSH, so I typed the commands straight into the AttackBox terminal in the split view. Submitting answers was its own small fight. The room auto-focuses the next empty answer box, which wakes my browser's password manager and detaches the automation from the tab, so I set the values via JavaScript and verified every answer against the room's task API rather than trusting the green banner.

## Takeaways

1. **Read robots.txt as a map, not a fence.** It is public by design and lists exactly the paths an owner thinks are sensitive. Anything that must stay private needs authentication, not a polite request to crawlers.
2. **Strip metadata before publishing, and trust it when investigating.** One `exiftool` run turned an anonymous PDF into a username, then a name, role and email. Defenders should scrub Author fields (`exiftool -all= file.pdf`) on anything public; investigators should prefer the artifact over context clues, as the Ade Marchetti red herring shows.

Room solved 100%: 3 tasks, 3 answers.
