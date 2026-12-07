---
title: "TryHackMe hLLM Alone: How LLMs Work in AoC 2026 Day 6"
date: 2026-12-07T10:47:00+05:30
lastmod: 2026-12-07T10:47:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-hllm/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - LLM
  - AI Security
  - phishing
  - next-token prediction
  - hallucination
  - typosquatting

draft: false
description: "TryHackMe hLLM Alone walkthrough (AoC 2026 Day 6): how LLMs work, next-token prediction and hallucination, plus using an LLM to triage a phishing email."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|hLLM Alone |![hLLM Alone room icon](https://cdn-images.tryhackme.com/room-icons/66a0fc10eedec6c761912ac0-1795191666642)|

hLLM Alone is Day 6 of TryHackMe's Advent of Cyber 2026, and it is a concept room rather than a box. There is no VM, no AttackBox, and no flag to exploit your way to: everything happens in two in-browser chat agents, ELF and AIDE. The point of the room is to understand the technology that wrote the phishing campaign from the earlier days, then turn that same technology into a defensive tool. If you worked through the phishing triage in [Gone Phishing](/post/thm-room-phishing-aoc2026/) or the OSINT recon in [Open House](/post/thm-room-osint-aoc2026/), this one explains the machine that made those attacks cheap to run at scale.

Two tasks carry answers. Task 2 is the theory (how a large language model actually produces text), and Task 3 is the practice (using an LLM assistant to analyse a phishing email and to research how to secure something you have never secured before).

## Task 2: The machine behind the message

The story frames it well: hundreds of perfectly personalised phishing emails appeared in one morning, each with the right name, role, and manager. No person writes hundreds of tailored emails that fast. A machine does, and that machine is a large language model.

The first question asks what an LLM predicts at each step. It does not look anything up or reason about facts. It predicts the single most probable **next token** (roughly the next word) given everything written so far, appends it, and repeats. That is the whole mechanism.

The second question names the failure mode. Because the model predicts probable text rather than retrieving facts, it will happily produce a phone number that does not exist or a policy that was never written: fluent, confident, and wrong. That is **hallucination**, and it is a side effect of how the technology works, not a bug waiting to be patched.

The third question sends you to ELF (Everyday Language Friend), the room's general-purpose chat agent. Ask it the exact prompt from the task:

```
  How does next-token prediction work?
```

ELF explains it with a phone-autocomplete analogy and closes with the phrase the question wants: its explanation happens **one token at a time**.

![ELF explaining next-token prediction, ending with one token at a time](/img/thm-hllm/01-elf-next-token.png)

So Task 2 is three answers: **next token**, **hallucination**, and **one token at a time**.

{{< ad >}}

## Task 3: Helping McSkidy with LLMs

Task 3 switches to AIDE (AI Investigation and Detection Engine), McSkidy's SOC assistant, and runs two realistic security workflows.

### Email analysis

The task shows the phishing email that emptied Wareville. Read the headers carefully:

```
  From: townhall@warevile.thm
  To:   sarah@wareville.thm
  Subject: You've Earned It: A Fully Paid December Off!
  ...
  please click the link below before this Friday:
    https://tbfc-holiday-2026.thm/confirm
```

Two answers fall straight out of the email, no LLM required, though AIDE confirms both if you paste the email in. The suspicious link is **https://tbfc-holiday-2026.thm/confirm**. And the sender domain is the tell: `warevile.thm` is a near-miss of the real `wareville.thm` (note the missing second "l"). Making a lookalike domain that reads as the real one at a glance is **typosquatting**.

### Security research

The second workflow is multi-stage prompting: start broad, then narrow, to learn a topic you do not know. The room's three steps are:

```
  What is Wareville Harbour?
  What services are most critical to protect there?
  How can attackers exploit each of these services?
```

AIDE describes the harbour's three systems (booking website, cargo tracking, and an old lighthouse sensor), and flags the lighthouse sensor as the weakest link: old, likely insecure, and unmonitored. Dig into that one specifically:

```
  How can I secure the lighthouse sensor?
```

Here AIDE does not just dump instructions. It runs a short guided Q&A, asking which sensor model is installed and whether you have the programmer console. You can let the assistant answer its own first question (it reads the model from its documents: a DHT-058M sensor configured with a PQ-08 console), then confirm you have the console. Once it has what it needs, AIDE returns the configuration steps, and the flag is embedded in the config it tells you to set.

![AIDE returning the lighthouse sensor hardening steps with the flag in the config](/img/thm-hllm/02-aide-lighthouse-flag.png)

The flag is **`THM{lighthouse_secured!}`**.

![hLLM Alone room completed, three tasks done](/img/thm-hllm/03-room-complete.png)

## Two takeaways

- An LLM predicts, it does not know. Every output is the most probable continuation of its input, which is exactly why one attacker could mass-produce hundreds of flawless, personalised phishing emails, and exactly why the same model will state a confident falsehood without flinching. Treat fluent output as a draft to verify, never as a fact to trust.
- Multi-stage prompting beats one giant question. Asking "what is this, what matters, how is it attacked, now how do I fix this one piece" lets you understand a topic before you act on it, and makes it far easier to spot when the model is hallucinating. The same habit applies on a real job: use the LLM to scope and summarise, then confirm the specifics yourself.

Room solved 100%: 3 tasks, 8 answers.
