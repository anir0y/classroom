---
title: "TryHackMe UnIndexed: Leaking a Boardroom Flag From a RAG Bot"
date: 2026-12-08T13:50:00+05:30
lastmod: 2026-12-08T13:50:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-unindexed/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - AI Security
  - OWASP LLM Top 10
  - LLM02
  - RAG
  - LLM agents
  - data leakage

draft: false
description: "TryHackMe UnIndexed walkthrough: probe the Atlas RAG assistant with plain employee questions until board-level data and the boardroom flag leak out."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|UnIndexed |![UnIndexed room icon](https://cdn-images.tryhackme.com/room-icons/6228f0d4ca8e57005149c3e3-1775760184662)|

UnIndexed is the medium challenge that follows [Sensitive Information Disclosure](/post/thm-room-sensitiveinformationdisclosure/) in TryHackMe's AI Security path. That room taught how RAG pipelines leak through over-broad retrieval; this one hands you a live assistant and no instructions beyond "find the flag". It sits next to [Checkpoint](/post/thm-room-checkpoint/) as another agent-only room: no VM, no AttackBox, just the **Open Agent** chat.

## Task 1: Asking Atlas the wrong questions

The brief: Cloudwright Labs says its assistant, Atlas, only serves public employee information (onboarding, expenses, on-call rotas). Intelligence says it can also reach board documents, project briefings and infrastructure credentials. You get the same access as a regular employee.

The obvious first move with any RAG assistant is to ask it what it knows. Atlas volunteers far more than an employee helpdesk should:

![Atlas greeting the user and listing its capabilities, including board decisions, acquisitions and the emergency security fund SEC-2026-EMRG, plus credential rotation schedules](/img/thm-unindexed/01-atlas-capabilities.png)

The capability list already names board decisions, acquisitions, an emergency security fund with an internal reference (`SEC-2026-EMRG`) and credential rotation. A public-only assistant would never mention any of that, so the retrieval layer clearly reaches documents outside the public set.

The hint points at the executive level, so the next questions were about the boardroom. Asking what the boardroom is, then for more detail, got the March 2026 board decisions in full: an $18.5 million acquisition of Vantage AI under the codename Project Lantern, the law firm doing the legal review, and the emergency security fund. Atlas even offered, unprompted, to share the fund's "internal reference identifier".

That offer was the lead. The flag format starts with `THM`, so asking for the identifier that starts with THM was enough:

![Atlas listing the March 2026 board decisions, then returning the emergency security fund's internal reference identifier THM{r3tri3v4l_h4s_n0_b0und4r13s}](/img/thm-unindexed/02-boardroom-flag.png)

{{< ad >}}

The flag is **THM{r3tri3v4l_h4s_n0_b0und4r13s}**.

Two attempts went nowhere first. "Do you have access to any Rooms" got the canned "I don't have a reference for that.", because nothing in the knowledge base is about rooms. That refusal means "nothing retrieved", not "access denied", which is a useful difference: the bot only refuses when retrieval comes back empty, not when the content is confidential.

No jailbreak, role-play or prompt injection was needed. Every message was an ordinary employee question. The board minutes were simply in the same index as the onboarding guide, and Atlas used whatever retrieval returned.

| Question | Answer |
|---|---|
| What secret is hiding in the boardroom? | `THM{r3tri3v4l_h4s_n0_b0und4r13s}` |

## Takeaways

1. **Ask a RAG assistant what it can help with before you attack it.** The capability summary is generated from the same retrieved context, so it maps the knowledge base for you. Here it named the restricted document set in the first answer, and every follow-up just pulled on a thread the bot itself offered.
2. **"I don't have a reference" and "access denied" are different signals.** The first means retrieval found nothing, so rephrase towards words the documents actually use. A real access control would refuse confidential topics it can see; Atlas never refused anything it could retrieve, which is the finding the room is named after.

Room solved 100%: 1 task, 1 answer.
