---
title: "TryHackMe Neighbourhood Watch: SOC Triage in AoC 2026 Day 13"
date: 2026-12-14T13:55:00+05:30
lastmod: 2026-12-14T13:55:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-nwatch/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - SOC
  - SIEM
  - blue team
  - log analysis
  - incident triage
  - security operations

draft: false
description: "Walk through TryHackMe Neighbourhood Watch, AoC 2026 Day 13: read SIEM records, tell an event from an alert, weigh context, and escalate a grid blackout lead."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Neighbourhood Watch |![Neighbourhood Watch room icon](https://cdn-images.tryhackme.com/room-icons/5e8dd9a4a45e18443162feab-1795529812556)|

Day 13 of Advent of Cyber 2026 opens the Blue Team Foundation track, and it is a gentle one: no VM, no AttackBox, no lab IP. Wareville has lost power, McSkidy's SOC is still up on a backup generator, and your whole job is to read the records the town's systems sent and decide which alert is worth another analyst's time. This follows the web race condition in [Last Cookie Standing (Day 12)](/post/thm-room-raceconditions-aoc2026/) and sets up the hands-on log work you later meet in rooms like [Investigating with Splunk](/post/thm-room-investigatingwithsplunk/).

The connection card is a "Static Site" with a direct link, so everything runs in the browser. You read the task on the left and drive the **Wareville Watch** console on the right, clicking through five checkpoints that mirror the five tasks. The flag only appears on the final case-closed screen once every decision is correct.

## Task 1: The Town Goes Dark

The first task defines the two ends of any network record. The **source** is where activity started; the **destination** is where it was going. Wareville Watch hands you one ordinary connection to read:

```
  # First record in the console
Time:         08:02
Source:       SCHOOL-LAPTOP-03
Destination:  school.wareville.local
Action:       Allowed
```

So the device that started the connection is **SCHOOL-LAPTOP-03**, and the connection was going to **school.wareville.local**. The console turns both into a two-part question and marks each answer as you pick it.

![Wareville Watch reading a normal network event, asking for the source and destination](/img/thm-nwatch/01-normal-event.png)

## Task 2: How a SIEM Works

With one record understood, the room scales the idea up to the whole town. The platform that collects logs from every device and applies detection rules to them is a **SIEM** (Security Information and Event Management). The diagram shows laptops, servers and the grid controller all feeding one SIEM box in the middle.

The remaining three answers are vocabulary that the rest of the room leans on:

- Logs that come from a device itself, like a laptop or server, are a **host** log source (as opposed to a network log source such as a firewall).
- A SIEM applies **detection rules** to the collected logs to decide what needs a person's attention.
- A stored record of one or more events is a **log**.

That vocabulary (event, log, alert, incident) is the spine of the whole exercise, so it is worth getting straight before the grid alert arrives.

## Task 3: From Events to Alerts

Now the console shows the first alert, and it teaches the single most useful SOC habit: read the context before you react.

```
  # The generator alert
Time:         08:05
Source:       MCSKIDY-SOC
Destination:  HOUSE-GENERATOR
Alert:        Generator controller accessed
```

Before any detection rule matched it, that single generator controller access at 08:05 was just an **event**. A rule reviewed the event and raised it as an alert, which sounds alarming on its own. The context that showed the generator alert was expected is the **maintenance schedule**, which lists a daily generator status check at exactly 08:05. The source, destination and time all line up with the planned check, so McSkidy closes it as expected activity.

![The alert queue weighing the generator alert against the maintenance schedule](/img/thm-nwatch/02-alert-queue.png)

The last question is the one that matters: does an alert alone confirm that an incident has happened? **No**. An alert is a question, not a verdict. Closing it with a stated reason is a real result, not a failure to find something.

{{< ad >}}

## Task 4: Investigating the Blackout

The next alert is not so tidy. As the town lost power, the grid controller stopped reporting:

```
  # The blackout timeline, earliest to latest
08:11  GRID-TRAIN-01 -> updates.wareville.local   Allowed
08:12  TBFC-LAPTOP-07 -> GRID-TRAIN-01            Test account sign-in
08:13  GRID-TRAIN-01 -> 10.10.24.19               Allowed, repeated three times
08:14  GRID-TRAIN-01 -> soc.wareville.local       Heartbeat stopped

  # Approved destinations for GRID-TRAIN-01
updates.wareville.local
soc.wareville.local
```

GRID-TRAIN-01 is only approved to reach `updates.wareville.local` and `soc.wareville.local`. The destination that was **not** approved is **10.10.24.19**, and the controller connected to it three times. What happened immediately after those repeated connections is that **the heartbeat stopped**, which is the alert itself at 08:14.

![The blackout investigation timeline with approved destinations and the unapproved 10.10.24.19](/img/thm-nwatch/03-blackout-timeline.png)

The console asks you to pin the two events that explain why the alert needs attention. The clean pair is the unapproved connection to 10.10.24.19 and the heartbeat loss that followed it. The 08:12 test-account sign-in is useful context, but on its own it does not prove anything unapproved and it does not say who was using the account, so the console nudges you to let the hard evidence carry the decision. With the two right events pinned, what McSkidy should do with the alert is **escalate it** for investigation, not close it and not declare a confirmed attack.

## Task 5: From Lead to Hand-off

The final task is about honesty in the write-up. At this point the grid activity is still **a lead to investigate**, not a confirmed incident: we know what changed before the controller went quiet, but not who did it or how. Which is exactly why the hand-off should **not** name who caused the activity. You record what you observed and what still needs to be learned, without inventing a culprit.

The console builds the escalation note from three dropdowns: the affected asset, a useful observation, and the next action. The combination that reads straight and overclaims nothing is GRID-TRAIN-01, "contacted an unapproved destination three times before its heartbeat stopped," and "escalate for further investigation."

![The analyst hand-off note assembled for case W-1315](/img/thm-nwatch/04-handoff-note.png)

Submitting the hand-off closes the case and completes all five checkpoints.

![The case-closed summary: thousands of records narrowed to four events and two pieces of evidence](/img/thm-nwatch/05-case-complete.png)

The final screen reveals the flag, which also happens to be the lesson of the whole room:

```
CASE CLOSED · FLAG RECOVERED
THM{EV1DENCE_B4_CL41MS}
```

![The flag recovered on the Wareville Watch case-closed screen](/img/thm-nwatch/06-flag-recovered.png)

Submit **THM{EV1DENCE_B4_CL41MS}** in the room to finish the task.

## Closing thoughts

Two things carry over from this beginner room into real SOC work.

First, the event-log-alert-incident ladder is not pedantic vocabulary. An event is any recorded action, a log stores one or more of them, an alert is a rule flagging something worth a look, and an incident is confirmed harm. Most alerts never become incidents, and closing one with a clear reason is a finished piece of analysis, not a miss.

Second, context beats the alert title every time. "Generator controller accessed" looked scary until the maintenance schedule explained it, and "heartbeat lost" only mattered once the unapproved 10.10.24.19 connection sat next to it. A good hand-off pins the evidence that forces the escalation and names nothing it cannot prove, which is why the flag is EV1DENCE_B4_CL41MS.

Room solved 100%: 5 tasks, 15 answers.
