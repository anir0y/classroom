---
title: "TryHackMe Footprints in the Snow: SSH Brute-Force Log Analysis"
date: 2026-12-19T11:20:00+05:30
lastmod: 2026-12-19T11:20:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-footprints/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - log analysis
  - SSH
  - brute-force
  - auth.log
  - hydra
  - Linux forensics
  - grep

draft: false
description: "TryHackMe Footprints in the Snow (Advent of Cyber 2026 Day 16): read Linux auth.log with grep to trace an SSH brute-force, the targeted users, and the crack."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Footprints in the Snow |![Footprints in the Snow room icon](https://cdn-images.tryhackme.com/room-icons/674d9727a22822c1eb46cb31-1795514579939)|

Footprints in the Snow is Day 16 of TryHackMe's Advent of Cyber 2026, and it hands McSkidy a compromised server instead of a packet capture. After the Wireshark work in [Who Turned Out the Lights](/post/thm-room-networktrafficanalysis-aoc2026/) and the malware triage in [The Pickpocket](/post/thm-room-malwareawareness-aoc2026/), the GET Bandits move from cutting Wareville's power to hammering an exposed SSH service with hundreds of password guesses. The whole room lives in one file, `/var/log/auth.log.1`, and the job is to read it with `grep` and answer four questions: did a brute-force happen, where did it come from, which accounts were hit, and did the attacker get in.

The connection card is a straight SSH box, no AttackBox and no split-view desktop. You start the lab machine, then log in to the compromised host as the `analyst` user with the password `Analyst123!`. Everything below runs inside that SSH session, which is exactly how a SOC analyst would triage the server after the fact.

## Task 1: Incident Detection

The opening task sets the scene. The GET Bandits found a forgotten server on the town network and threw hundreds of failed logins at it before the SOC could block them. The single prompt is a **No answer needed** acknowledgement that the lab machine is up. I clicked **Start Lab Machine**, waited for the IP to appear on the connection card, and marked the task complete.

## Task 2: Starting From the Basics

Before chasing the attacker, the task explains what SSH is: a protocol for connecting to a remote machine securely, where the server checks a username and password (or an SSH key) before granting a shell. It walks through password authentication versus key authentication and makes the key point that passwords can be guessed, which is the whole premise for the next task.

The only question wants you to actually connect and look around:

- **What UID number do you see after running the `id` command on the compromised host?** Log in with the supplied credentials and run `id`. The `analyst` account is UID **1002**.

```bash
  # Connect to the compromised host, then check the account
ssh analyst@MACHINE_IP
  # password: Analyst123!
id
  #   uid=1002(analyst) gid=1002(analyst) groups=1002(analyst),4(adm),27(sudo)
hostname
  #   cort-srv
```

![id and hostname output on the compromised host cort-srv showing UID 1002 for the analyst user](/img/thm-footprints/01-id.png)

The `adm` group membership matters for the rest of the room: it is what lets `analyst` read `/var/log/auth.log` without `sudo`, since those files are owned by `syslog:adm`.

## Task 3: Threat Actor's Side

This task explains the attack from the GET Bandits' point of view. A brute-force attack is simple: keep trying passwords until one works. Doing it by hand with the `ssh` command is far too slow for thousands of guesses, so attackers automate it.

- **Which tool do attackers regularly use for brute-force attacks?** The task walks through the classic fast login cracker, **hydra**, with the syntax `hydra -l username -P passwords.txt ssh://server_ip`. The `-l` sets the username, `-P` points at a password list, and the valid-login line is the payoff:

```text
  # The line hydra prints when a guess lands (example from the task)
[22][ssh] host: 10.81.116.39   login: it-backup   password: Password321!
```

That one line is the whole reason weak passwords are dangerous: the SSH service itself was never broken, the account's password was just easy to guess.

{{< ad >}}

## Task 4: Ready to Detect

Now the defender's turn. Every SSH login attempt leaves a trace in `/var/log/auth.log`, and this room backdates the real evidence into `/var/log/auth.log.1`. Three log phrases carry the whole investigation: `Failed password` (wrong password), `invalid user` (the account does not exist), and `Accepted password` (a successful login). Five questions, all answered with `grep`.

**Was the server actually under a brute-force attack? (Yea/Nay)** A single failed login is normal; hundreds from one source is an attack. Counting the failures makes the answer obvious, so the answer is **Yea**.

```bash
  # How many failed logins, and where did they come from?
grep -c "Failed password" /var/log/auth.log.1
  #   1200
grep "Failed password" /var/log/auth.log.1 | grep -oE "from [0-9.]+" | sort | uniq -c | sort -rn
  #   1200 from 192.168.130.54
```

![1200 failed SSH passwords in auth.log.1 all originating from 192.168.130.54](/img/thm-footprints/02-bruteforce.png)

**Which IP address was used for the brute-force attack?** Every one of those 1200 failures comes from a single source, so the attacker IP is **192.168.130.54**. One host, 1200 guesses, is as clean a brute-force signature as it gets.

**Which users were targeted by the brute-force attack? List them in alphabetical order.** Pulling the username out of each failed and invalid line and counting them shows three accounts under fire. In alphabetical order they are **it-admin, it-backup, it-support**.

```bash
  # Which usernames did the attacker try?
grep -E "Failed password" /var/log/auth.log.1 \
  | grep -oE "for (invalid user )?[a-z-]+ " | sed "s/invalid user //" \
  | sort | uniq -c | sort -rn
  #   430 for it-backup
  #   425 for it-admin
  #   345 for it-support
```

**Which of the user accounts actually exists on the system?** This is the clever part. When SSH rejects a login for an account that does not exist, it logs `invalid user`; when the account exists but the password is wrong, it only logs `Failed password`. So the account missing from the `invalid user` list is the one that is real.

```bash
  # Accounts the server flagged as non-existent
grep "invalid user" /var/log/auth.log.1 | grep -oE "invalid user [a-z-]+" | sort -u
  #   invalid user it-admin
  #   invalid user it-backup
```

![auth.log shows it-admin and it-backup flagged as invalid user, leaving it-support as the real account](/img/thm-footprints/03-users.png)

Only `it-admin` and `it-backup` ever appear as `invalid user`. `it-support` never does, which means it is a real account on the box, so the answer is **it-support**. That is also the account the attacker would most want to crack, because guesses against it can actually succeed.

**When was the active user's password first cracked during the brute-force attack? (YYYY-MM-DD HH:MM:SS)** A successful login is logged as `Accepted password`. Grepping for it shows exactly when the GET Bandits got in:

```bash
  # Did the attacker succeed, and when?
grep "Accepted password" /var/log/auth.log.1
  #   2026-07-28T10:27:29 ... Accepted password for it-support from 192.168.130.54 port 50260 ssh2
  #   2026-07-28T10:34:00 ... Accepted password for it-support from 192.168.130.54 port 50600 ssh2
```

![Accepted password for it-support from 192.168.130.54, the first successful login at 2026-07-28 10:27:29](/img/thm-footprints/04-cracked.png)

Two successful logins for `it-support`, both from the same attacker IP. The first one is the moment the password fell, so the answer is **2026-07-28 10:27:29**. The timestamp in the log carries a `.630578+00:00` fraction and timezone, but the question only wants the whole second, so the trailing microseconds are dropped.

That closes the case: the GET Bandits brute-forced SSH from 192.168.130.54, tried three IT accounts, and cracked the one that existed (`it-support`) at 10:27:29 UTC on 28 July 2026.

## Two takeaways

First, `invalid user` versus `Failed password` is a free account-enumeration oracle sitting in every auth log. The server tells you which usernames are real just by logging them differently, which is useful to a defender reading the aftermath and to an attacker tuning the next run. The defensive fix is the same one the room hints at: disable password authentication and require SSH keys, so repeated guesses have nothing to land on.

Second, a brute-force investigation is three `grep` passes, not a tool. `Failed password` with a count and a source gives you the attack and the IP, `invalid user` separates real accounts from noise, and `Accepted password` tells you whether and when it worked. Reach for a SIEM when the volume demands it, but on a single compromised host, `grep` over `auth.log` answers the whole who, where, and when.

Room solved 100%: 4 tasks, 9 answers.
