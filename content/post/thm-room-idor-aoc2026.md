---
title: "TryHackMe Next Door Neighbour: IDOR in AoC 2026 Day 9"
date: 2026-12-09T22:29:00+05:30
lastmod: 2026-12-09T22:29:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-nextdoor/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - IDOR
  - access control
  - broken access control
  - web security
  - enumeration

draft: false
description: "Walk through TryHackMe Next Door Neighbour, AoC 2026 Day 9: log in, change the user_id parameter to read another subscriber account, and loot the IDOR flag."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Next Door Neighbour |![Next Door Neighbour room icon](https://cdn-images.tryhackme.com/room-icons/66a0fc10eedec6c761912ac0-1795191712401)|

Day 9 of Advent of Cyber 2026 is the gentlest web bug there is, and the most common one in real bug bounty: an Insecure Direct Object Reference (IDOR). The Wareville Gazette subscriber portal puts your account number straight in the address bar, and never checks whether the account you ask for is actually yours. This one follows the directory brute-forcing in [Behind Every Door (Day 8)](/post/thm-room-directorybruteforcing-aoc2026/) and the web fundamentals in [Home (Page) Alone (Day 7)](/post/thm-room-webbasics-aoc2026/).

All traffic to the target ran from the TryHackMe AttackBox over SSH. The target was `10.10.10.10` in this writeup; yours will differ.

## Task 1: The Portal Has Been Busy

McSkidy is worried the GET Bandits have been through the Gazette's subscriber portal, so she logs in with her own subscriber account and tries the first thing an attacker would. No answer needed here, just start the lab machine and the AttackBox.

The room hands you McSkidy's credentials, `mcskidy` with a password, and tells you her subscriber reference is 54. The portal is a small PHP app: `/` is a sign-in form that posts to `/index.php`, and `/account.php?user_id=<n>` is the page that shows one subscriber's details. Without a session, `account.php` just redirects you back to the login.

```bash
  # from the AttackBox
TARGET=10.10.10.10
curl -s -c /tmp/j -d 'username=mcskidy&password=REDACTED' http://$TARGET/index.php -o /dev/null -w 'login HTTP %{http_code}\n'
curl -s -b /tmp/j "http://$TARGET/account.php?user_id=54" | sed -e 's/<[^>]*>/ /g' | tr -s ' '
  # McSkidy, Subscriber reference 54, mcskidy@tbfc.thm, 14 Frostmill Road
```

That is her own account. Everything so far is normal and allowed.

{{< ad >}}

## Task 2: One Number Away

The whole flaw is in the address bar. The page decides which account to show from one parameter: `account.php?user_id=54`. The name is `user_id` and the value is McSkidy's slot number. She is not seeing her account because she signed in as herself, she is seeing it because the address says 54. Change that number and the portal hands over somebody else's account, no second check.

**The parameter in the address bar that decides which account is displayed is `user_id`.**

The second question wants the flag in the head of security's account notes. The hint is the giveaway: accounts are numbered in the order they were created, so the head of security, the oldest staff account, is `user_id=1`. Rather than guess, enumerate. An attacker would script every number from 1 upwards, which is exactly how breaches of millions of records happen.

```bash
  # reuse McSkidy's session cookie, sweep the id space
for i in $(seq 1 60); do
  echo -n "id=$i "
  curl -s -b /tmp/j "http://$TARGET/account.php?user_id=$i" \
    | grep -oE 'Subscriber reference [0-9]+|Head of Security|THM\{[^}]+\}' | tr '\n' ' '
  echo
done
```

Account 1 is Wendell Barlowe, a staff account marked Head of Security, and his private notes hold the flag.

```bash
curl -s -b /tmp/j "http://$TARGET/account.php?user_id=1" \
  | grep -oE 'Wendell Barlowe|Head of Security|THM\{[^}]+\}'
  # Wendell Barlowe
  # Head of Security
  # THM{REDACTED}
```

![IDOR against account.php?user_id=1 leaking the head of security account and flag](/img/thm-nextdoor/02-idor-flag.png)

**The flag in the head of security's account notes is `THM{n3v3r_ch3ck3d_th3_t1ck3t}`.**

His notes are worth reading too: he had spotted that every targeted household had a name on the Gazette's own staff page, and that the phishing emails quoted articles the Gazette had already printed. He raised it with the council twice and was told not to alarm anyone. The IDOR hands an attacker that intelligence along with everyone's address and payment details.

## Task 3: Hiding the Number Is Not a Fix

The tempting fix after finding an IDOR is to make the number harder to read, and the room walks through why that fails. No answer needed, just the lesson.

First attempt: disguise it. Instead of `user_id=54` the site sends `user_id=NTQ=`, which looks cryptic but is just `54` in Base64. That is a costume, not a lock. An attacker decodes it, adds one, re-encodes, and carries on.

```bash
echo -n NTQ= | base64 -d   # -> 54
echo -n 55 | base64         # -> NTU=
```

Second attempt, better: give every account a long random identifier so there is no next number to guess. This genuinely raises the bar, but it still is not a fix. If an attacker gets hold of a valid identifier another way, from a shared link or a forwarded email, the site hands over that account just as happily. Guessing got harder, asking did not.

The only thing that actually closes an IDOR is an authorization check on the server, every single time: before returning account N, confirm the logged-in user is allowed to see account N. Authentication ("who are you?") is not authorization ("are you allowed this specific thing?"). The Gazette did the first and skipped the second, treating "logged in as somebody" as permission to see anybody.

## Takeaways

- IDOR is an authorization bug, not an authentication one. A correct login and a valid session do not make a missing access-control check safe. The server has to verify ownership on every object fetch, because anything the browser is trusted to enforce can simply be ignored. In bug bounty this is the highest-volume web finding: increment an `id`, swap a UUID from another response, flip an owner field, and see if the data comes back.
- Obscurity is not access control. Base64, hashing the id, or switching to random GUIDs all slow an attacker down but none of them decide who is allowed to read what. Treat a "hard to guess" identifier as a speed bump, and always test whether a known-valid identifier from one account still works from another session.

Room solved 100%: 3 tasks, 2 answers.
