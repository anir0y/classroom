---
title: "TryHackMe Home (Page) Alone: Web Basics in AoC 2026 Day 7"
date: 2026-12-08T07:47:00+05:30
lastmod: 2026-12-08T07:47:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-pagealone/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - web basics
  - HTML
  - CSS
  - HTTP
  - DNS
  - phishing

draft: false
description: "TryHackMe Home (Page) Alone walkthrough (AoC 2026 Day 7): web basics through a phishing page, its HTML and CSS source, the DNS lookup and the HTTP request."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Home (Page) Alone |![Home (Page) Alone room icon](https://cdn-images.tryhackme.com/room-icons/66a0fc10eedec6c761912ac0-1795191685845)|

Home (Page) Alone is Day 7 of TryHackMe's Advent of Cyber 2026. On Day 6 ([hLLM Alone](/post/thm-room-llm-aoc2026/)) McSkidy used an LLM to triage the phishing email that emptied Wareville, and the [Gone Phishing](/post/thm-room-phishing-aoc2026/) day covered how that kind of email is built. Today the target is the link inside it, `https://tbfc-holiday-2026.thm/confirm`. The attackers already took the site down, but TBFC kept a copy, and the room uses it to teach how a web page is put together and how a browser fetches it.

It is a static-site room: no VM, no AttackBox. The **View Site** button opens an in-browser app with three tabs: **The Site** (what the victim saw), **The Code** (the HTML behind it) and **The Request** (the DNS lookup and HTTP exchange). Task 1 is an intro with no answer.

## Task 2: Reading the phishing page

The first tab is the page the victims landed on: a festive "TBFC Holiday Gift Portal" that asks for your name, team, the systems you use every day, your security tools and, in a red box, your current system password.

![The TBFC Holiday Gift Portal phishing form asking for name, department, daily systems, current system password and security tools, with a Claim My Gift button](/img/thm-pagealone/01-phishing-form.png)

Nothing about it needs JavaScript. It is a plain HTML form that collects everything an attacker would want before an intrusion: who you are, what software runs inside TBFC, what would detect them, and a working password.

The structure of a page is defined by **HTML**, the language of tags like `<p>`, `<h1>` and `<form>`. The second tab shows the source with annotations:

![The page source annotated line by line: the style block with body background #fdf6e3, the form using method POST to /submit, the password input and the submit button](/img/thm-pagealone/02-page-source.png)

The `<style>` block on lines 6 to 10 is the CSS. The first rule sets the page background:

```css
body   { background: #fdf6e3; font-family: Arial; }
h1     { color: #1a4731; }
button { background: #c9a84c; color: #1a4731; }
```

So the background hex is **#fdf6e3**, the cream colour you see in the screenshot. The two lines worth noticing as a defender are 17 and 28-29: `<form method="POST" action="/submit">` sends every field to the attacker's server, and `<input type="password">` asks for a credential that no real HR form would ever need.

The third question asks which language adds animation and interactivity. That is **JavaScript**, the one pillar this page does not use.

{{< ad >}}

## Task 3: Following the request

Before any HTML arrives, the browser has to find the server. The **The Request** tab walks through it: the browser asks a DNS resolver for `tbfc-holiday-2026.thm`, gets back an IP address, connects to it, and sends an HTTP request.

![The Request tab showing the DNS lookup resolving tbfc-holiday-2026.thm to 10.10.87.42, then the GET /confirm request headers and the HTTP/1.1 200 OK response headers](/img/thm-pagealone/03-dns-and-http.png)

The exchange in text form:

```text
  DNS: tbfc-holiday-2026.thm -> 10.10.87.42

GET /confirm HTTP/1.1
Host: tbfc-holiday-2026.thm
User-Agent: Mozilla/5.0
Accept: text/html

HTTP/1.1 200 OK
Content-Type: text/html
Content-Length: 1842
Set-Cookie: session=abc123; HttpOnly
```

The phishing domain resolves to **10.10.87.42**, the browser identified itself with the User-Agent **Mozilla/5.0**, and the server answered with status **200** (OK). Opening the page is a `GET`; clicking "Claim My Gift" sends a second request, a `POST` to `/submit`, carrying the form data.

| Question | Answer |
|---|---|
| Language for page structure | `HTML` |
| Background hex value | `#fdf6e3` |
| Language for animation and interactivity | `JavaScript` |
| IP of tbfc-holiday-2026.thm | `10.10.87.42` |
| User-Agent header | `Mozilla/5.0` |
| Status code | `200` |

A note on how this run went: the questions were already marked correct on my account when I opened the room, so I did not submit anything again. I went through all three tabs of the app to capture the evidence above, and checked the same values against the app's JavaScript bundle, where `#fdf6e3`, `10.10.87.42`, `User-Agent: Mozilla/5.0` and `HTTP/1.1 200 OK` appear as literals.

## Takeaways

1. **Read the form before you trust the page.** The visible page looked festive and professional. The source showed a `POST` to the site owner and a password field, which is all you need to call it credential harvesting. When a link is suspicious, view-source is the fastest triage tool you have.
2. **Every page load leaves a DNS and HTTP trail.** The domain-to-IP lookup, the request method, the User-Agent and the status code are exactly the fields that proxy and DNS logs record. Knowing what a normal `GET` then `200` looks like is what lets you spot the `POST` to a phishing domain in the logs later.

Room solved 100%: 3 tasks, 7 answers.
