---
title: "TryHackMe Who's Home: Audit User Accounts to Find the Imposter"
date: 2026-12-01T22:53:00+05:30
lastmod: 2026-12-01T22:53:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-whoshome/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - Windows
  - Event Viewer
  - user accounts
  - incident response
  - blue team
  - SOC

draft: false
description: "TryHackMe Who's Home walkthrough: audit Windows user accounts, filter Event Viewer for 4720 and 4624, and disable the imposter account to find who's home."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Who's Home? |![Who's Home room icon](https://cdn-images.tryhackme.com/room-icons/6228f0d4ca8e57005149c3e3-1794583718136)|

Who's Home? is Day 1 of Advent of Cyber 2026, an easy, beginner-friendly room that drops you onto McSkidy's workstation (a simulated Windows build called ElfOS) and asks a simple question: everyone has left Wareville for the holidays, so who is still logging in? The whole room is account hygiene and log reading, no exploitation. If you like this blue-team angle, it pairs well with my [Investigating Windows walkthrough](/post/investigatingwindows/), and if you are collecting Advent of Cyber days, see last year's [BreachBlocker Unlocker](/post/thm-room-sq4-aoc2025-32LoZ4zePK/). The machine is a browser-based static site (click View Site, then Power On), so there is no AttackBox or VPN to set up.

## Task 4: Setting the Scene

Tasks 1 to 3 are the usual event welcome, the TryHackMe tutorial, and a nudge to join the community. Task 4 sets up the concepts. The one question is the warm-up: what piece of software tells the hardware what to do, manages accounts, and runs your programs? That is the **Operating System**. Everything else in the room (users, groups, event logs) is a feature the operating system provides.

## Task 5: Keys to the Workshop

This task defines the three things you will actually use on the workstation.

The group that grants an account full, unrestricted control of a Windows machine is **Administrators**. Membership in that group is the master key, so it is the first thing to check on any account you are not sure about.

The tool that keeps a record of events as they happen (logins, account changes, service starts) is **Event Viewer**. Each entry carries an Event ID that tells you what happened.

Two Event IDs matter today: 4720 means a user account was created, and the one that records a successful login is **4624**. Between the two you can reconstruct when an account first appeared and every time it has signed in since.

{{< ad >}}

## Task 6: The Uninvited Guest

Now the investigation. Click View Site, Power On, and McSkidy logs into her admin account automatically. The desktop has Local Users and Groups, Event Viewer, Mail, and a Notice Board. The job is to find the one account that should not be there and disable it.

### Step 1 and 2: who has access, and who is an admin

Double-click **Local Users and Groups** to list every account on the machine.

![ElfOS Local Users and Groups listing all eight accounts](/img/thm-whoshome/01-local-users.png)

Eight accounts: Administrator, betti_user (full name Betti Dangs), buzz, Guest, holly, McSkidy_Admin, svc_backup, and vihari. Nothing jumps out from the list alone, so open the **Groups** folder and double-click **Administrators** to see who holds the master key.

![Administrators group members: Administrator, betti_user, McSkidy_Admin, vihari](/img/thm-whoshome/02-administrators.png)

Four admins: Administrator, McSkidy_Admin (that is McSkidy), vihari, and **betti_user**. McSkidy and vihari are expected. betti_user having admin rights is the first real flag: an account I do not recognise sitting in the Administrators group.

### Step 3: who is new

Double-click **Event Viewer**, which opens on the Security log, then click **Filter Current Log** and enter `4720` to show only account-creation events.

![Event Viewer filtered to Event ID 4720 showing three account creations](/img/thm-whoshome/03-filter-4720.png)

Three accounts were ever created here. Click the one from 29 Nov at 23:47:36 to read its details.

![Event 4720 showing Administrator created the betti_user account](/img/thm-whoshome/04-4720-betti-created.png)

The detail pane is damning: the built-in **Administrator** account created **betti_user** late at night on 29 November. The other two creations are older and ordinary (vihari created buzz, and vihari created holly weeks ago).

### Step 4: who was active last night

Wareville emptied at 18:00 on 30 Nov and McSkidy logged in at 08:00 on 1 Dec, so anything in between happened while the town was supposed to be empty. Re-open Filter Current Log and change the Event ID to `4624` for successful logins.

![Event Viewer filtered to Event ID 4624 showing twelve logins](/img/thm-whoshome/05-filter-4624.png)

Three logins fall inside that overnight window: vihari at 22:15, svc_backup at 02:00, and betti_user at 03:12. Clicking the betti_user login shows it was a remote session.

![Event 4624 detail: betti_user logged on with Logon Type 10, Remote, at 03:12](/img/thm-whoshome/06-4624-betti-login.png)

Logon Type 10 is a remote login. So an unfamiliar admin account, created by the emergency Administrator account two nights ago, logged in remotely at 3am while the town was empty. That is a strong lead, but the room wants you to clear the other suspects before acting, which is the right instinct: a login alone is not guilt.

### Step 5: check the alibis

Open the **Notice Board** and the **Mail** app and look for a reason each overnight account would legitimately be active.

![ElfOS Notice Board with sticky notes about the intern, backups, and the Administrator account](/img/thm-whoshome/07-notice-board.png)

The Notice Board clears two suspects and adds context for a third. "Welcome to our new intern, Buzz" confirms **buzz** is a real new hire (and answers the intern question). "Backups run every night at 2am, please don't switch the workstation off" explains svc_backup's clockwork 02:00 service login. And one note is load-bearing in hindsight: "the built-in Administrator account is for emergencies ONLY, nobody should be using it" signed by Vihari. Yet the 4720 event showed that very account creating betti_user.

The Mail app closes the loop on vihari.

![Mail: Employee of the Month is Vihari, who logs in remotely over the holidays](/img/thm-whoshome/08-mail-vihari.png)

HR's email names **Vihari** as Employee of the Month and, crucially, says he will be logging in remotely over the holidays to keep an eye on the systems. That alibis his 22:15 remote login. Holly's email is an out-of-office until 2 Jan, so she is away entirely.

That accounts for everyone who logged in overnight except one. betti_user has a remote 3am login, admin rights, a recent creation by the emergency account, and nowhere, not a note, not an email, that explains why it exists. It is the uninvited guest.

### Step 6: lock them out

Back in Local Users and Groups, double-click **betti_user**, tick **Account is disabled** on the General tab, and click Apply. Pick the wrong account and the room warns you and switches it back on; pick the right one and you get the flag.

![Account disabled confirmation revealing the flag after disabling betti_user](/img/thm-whoshome/09-flag-disabled.png)

The flag is **`THM{b3tt1_d4ngs_l0ck3d_0ut}`**. The name is the room's little joke: say "Betti Dangs" out loud. To recap the Task 6 answers: the Employee of the Month is **Vihari**, the new intern is **Buzz**, and the imposter you disable for the flag is betti_user.

One note on the mechanics: this is a static-site lab, so the answers register as you work through the GUI rather than by typing them into the task boxes. Disabling the right account is what marks the room complete.

## Two takeaways

First, the account that gets caught is rarely the one doing something loud; it is the one with no reason to exist. Every overnight login here had a benign explanation except one, and the gap, not the activity, was the signal. On a real engagement the same holds: enumerate who should have access, then look for the account that nobody can account for.

Second, 4720 and 4624 are the two Windows Security Event IDs worth memorising for exactly this kind of triage. 4720 tells you when and by whom an account was born; 4624 (with its Logon Type) tells you how and when it has been used. A fresh account created by a dormant admin and then used for a remote login is a classic persistence pattern, and it looks the same whether the target is a Christmas story or a production domain.

Room solved 100%: 6 tasks, 10 answers.
