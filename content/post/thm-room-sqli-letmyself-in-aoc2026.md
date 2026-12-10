---
title: "TryHackMe Let Myself In: SQL Injection Login Bypass (AoC 2026)"
date: 2026-12-10T22:24:00+05:30
lastmod: 2026-12-10T22:24:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-letmyself-in/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - SQL injection
  - authentication bypass
  - OWASP Top 10
  - parameterised queries
  - web security

draft: false
description: "TryHackMe Let Myself In (Advent of Cyber 2026 Day 10) walkthrough: bypass the Bank of Wareville admin login with a classic OR 1=1 SQL injection payload."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Let Myself In |![Let Myself In room icon](https://cdn-images.tryhackme.com/room-icons/66a0fc10eedec6c761912ac0-1795191757018)|

Let Myself In is Day 10 of TryHackMe's Advent of Cyber 2026, and it is the gentlest kind of web challenge: a single SQL injection payload typed into a login form. After the directory brute-forcing of [Behind Every Door](/post/thm-room-directorybruteforcing-aoc2026/) and the IDOR in [Next Door Neighbour](/post/thm-room-idor-aoc2026/), this room drops the GET Bandits' signature move, the `' OR 1=1 -- ` authentication bypass, against the Bank of Wareville admin portal. If you want the deeper end of the same topic afterwards, [Advanced SQL Injection](/post/thm-room-advancedsqlinjection/) picks up where this leaves off.

This is a static-site room. There is no AttackBox, no VM, and no target IP to scan. The whole thing runs in a browser app that TryHackMe loads into the split-screen view, so the work is entirely in the login form. The flag is handed to you on the admin dashboard the moment the bypass lands.

## Task 1: Introduction

The opening task is story and theory, with a single "no answer needed" prompt to acknowledge you are tracking the GET Bandits. The connection card is the important part: it answers **No** to "start the AttackBox", **No** to "start a VM", **Yes** to "split screen available" and **Yes** to "direct link available". That is the signature of a static-site lab. Nothing to deploy, nothing to SSH into, so I clicked **Check** to clear the prompt and moved on.

## Task 2: Breaking In

Clicking the green **View Site** button at the top of Task 2 loads the Bank of Wareville admin portal in the right-hand split screen. It is a login form with a username and password field, and a genuinely nice teaching touch: a live **QUERY PREVIEW** panel that shows exactly how your input gets concatenated into the SQL query as you type.

![Bank of Wareville admin login form with the live query preview panel showing the raw SQL query](/img/thm-letmyself-in/01-login-form.png)

### What is an authentication bypass

The first question is conceptual. The task walks through the ways attackers get past a login (default credentials, logic flaws, session tricks, and SQL injection) and asks what type of vulnerability lets an attacker manipulate SQL queries through user input. The answer is **SQL injection**.

The mechanics are worth stating plainly because the whole room rests on them. A naive login builds its query by pasting your input straight into a string:

```
  # the vulnerable query, with my input dropped in verbatim
SELECT * FROM users WHERE username = 'mcskidy' AND password = 'letmein';
```

If the application does not treat that input as data, you can close the string early and rewrite the logic.

### Walking past the login

In the username field I typed the classic payload:

```
  # typed into the username field (note the trailing space after --)
' OR 1=1 -- 
```

The query preview updates instantly and shows what the database will actually run:

![The OR 1=1 payload in the username field, with the query preview showing the broken query and commented-out password check](/img/thm-letmyself-in/02-payload-query-preview.png)

```
  # how the app concatenates it
SELECT * FROM users WHERE username = '' OR 1=1 -- ' AND password = '';
```

Three moves, each doing one job:

- The opening `'` closes the username string early, leaving it empty.
- `OR 1=1` is a tautology, a condition that is always true, so the `WHERE` clause matches every row regardless of username or password.
- `-- ` starts a SQL comment, so the database throws away the rest of the line, the entire `AND password = ...` check included. The trailing space after `--` matters in MySQL, which needs whitespace after the comment marker.

The query now reads as "find any row where the username is empty or where 1=1", and since 1=1 is always true, it returns every user. The app sees rows come back, assumes the login worked, and waves me through. No password required.

{{< ad >}}

### You're in

The portal swings open onto the admin dashboard, and the flag is front and centre.

![Access Granted dashboard banner with the captured flag THM{SN34K3D_P45T_TH3_FR0NT_D00R}](/img/thm-letmyself-in/03-access-granted-flag.png)

The flag displayed on the admin dashboard is **THM{SN34K3D_P45T_TH3_FR0NT_D00R}**.

Behind the flag, the dashboard shows the real prize McSkidy came for: the GET Bandits' Operation Files, a log of the endpoints the crew has been hitting across Wareville. The same panel also lays out exactly why the attack worked and how to stop it.

![GET Bandits Operation Files table alongside the vulnerable versus secure query comparison](/img/thm-letmyself-in/04-operation-files-and-fix.png)

### The two remaining questions

The dashboard's "How to Fix This" panel answers the last two questions directly. It asks what type of SQL query defence treats user input as data rather than executable code. That is **parameterised queries** (also called prepared statements), where the input is passed separately from the query text so it can never change the query's structure:

```
  # the secure version: input is bound, not concatenated
query = "SELECT * FROM users WHERE username = %s AND password = %s"
cursor.execute(query, (username, password))
```

The final question asks for the name of the `--` sequence that tells the database to ignore the rest of a line. That is a **comment**. It is the piece that let me discard the password check entirely.

A small note on answer formats: question 3 accepts multiple phrasings (parameterised queries, prepared statements, parameterized queries all work), and the flag field wants the exact `THM{...}` string copied from the dashboard, which has a Copy Flag button for precisely that reason.

## Takeaways

**The bug is trust, not the quote mark.** The payload only works because the application pastes user input directly into the query string and runs the result. The `'` and `OR 1=1` are just the tools that expose that trust. This is why the fix is not "filter out quotes" but parameterised queries: bind the input as data and the database never parses it as part of the query, so there is no string to break out of. Blocklisting characters is a losing game; separating code from data ends it.

**Authentication bypass pays out big, which is why it stays on the OWASP Top 10.** One quote in the right field and you land in an admin account with everything behind it exposed. On a real engagement the same instinct applies: test every login, search and lookup field for injection before anything fancier, because a login bypass hands you more than any amount of careful enumeration. The lab's live query preview is a luxury you will not get in the wild, but the thought process (close the string, make the condition true, comment out the rest) is the same against a real target.

Room solved 100%: 2 tasks, 5 answers.
