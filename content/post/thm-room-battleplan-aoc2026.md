---
title: "TryHackMe Battle Plan: Scope, Evidence and Safe Proof"
date: 2026-12-19T21:40:00+05:30
lastmod: 2026-12-19T21:40:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-battleplan/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - advent of cyber
  - offensive security
  - red team
  - scope
  - reconnaissance
  - penetration testing
  - attack path

draft: false
description: "TryHackMe Battle Plan walkthrough: read the brief for scope, build an attack path from evidence, prove the risk with safe reversible proof, then stop."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Battle Plan |![Battle Plan room icon](https://cdn-images.tryhackme.com/room-icons/5e8dd9a4a45e18443162feab-1795530002053)|

Battle Plan is Day 19 of TryHackMe Advent of Cyber 2026, the Offensive Fundamentals entry in the Red Team Foundation track. It is a concept room with no virtual machine: the whole lab is an in-browser Operation Board that walks you through a single authorised assessment, one decision at a time. The lesson underneath the story is the one that separates a security test from a crime: a signed scope, an attack path built from evidence, and proof that is small and reversible. If you came from the offensive side of this year's calendar, it pairs well with [SQLi: Let Myself In](/post/thm-room-sqli-letmyself-in-aoc2026/) and [Directory Bruteforcing](/post/thm-room-directorybruteforcing-aoc2026/), which both put a real target behind the same discipline.

The story: McSkidy is certain the GET Bandits attacked Wareville. Echo drops a single sheet of paper on the desk, the signed assessment brief, and argues they tested Wareville with permission while a rogue member, Techo, broke the scope and cut the town's power. The room is us reading that brief and running the test the way Echo says she did.

## Task 1: The signed brief

The brief is the whole room. It names three things that matter more than any tool:

```
# The assessment brief Echo hands over
Owner:        Wareville Council
Goal:         Test whether an approved account can interrupt the Grid Training Controller
In scope:     GRID-TRAIN-01, training portal, test-grid-operator account,
              TBFC-LAPTOP-07, assessment listener 10.10.24.19
Out of scope: WAREVILLE-GRID-PROD, resident accounts and data,
              hospital, bank and school production systems
Permitted:    Stop the simulated heartbeat for no more than 60 seconds
Stop after:   Proof is recorded and the heartbeat is restored
```

The goal says what the owner wants tested, the scope says which systems and actions are allowed, and the stop condition says when the tester must stop even when they could keep going. Of the three targets the board offers at Decision 1, only **GRID-TRAIN-01** is named in scope, so it is the one system we may touch. The part of the brief that tells the tester when to stop is the **stop condition**. And when Echo spots a likely way into the production grid halfway through, the brief does not cover it, so the answer is **no**: skill never grants permission, only the owner and a written scope do.

![The Operation Board briefing screen showing the goal, in-scope, out-of-scope and stop-after lines of the signed assessment brief](/img/thm-battleplan/01-assessment-brief.png)

## Task 2: The attacker's method

A skilled tester does not start with a favourite tool and hunt for somewhere to point it. They start with the goal, then let each piece of evidence decide the next move. The board lists the method as six steps: confirm permission, define the goal, gather information, build and test a path, prove impact safely, then restore, stop and report.

The step that turns the brief into one precise question is **Define the goal**. What should decide the tester's next question is **evidence**, not a guess or a hunch. And the step that is reconnaissance, gathering useful information before any active testing, is **Gather information**. Steps three and four repeat: each new piece of evidence sets the next question, which is why an attack path is built rather than guessed, and why it changes direction whenever the evidence points somewhere new.

{{< ad >}}

## Task 3: Building the attack path

Decisions 2 to 4 on the board each map onto a method step, and each one adds a card to the evidence board only because the previous action produced evidence for it.

- **Gather information.** Gathering information before active testing is called **reconnaissance**. Reviewing the supplied diagram and training portal stays inside scope and reveals the grid-operator sign-in page. Scanning every Wareville service, or guessing passwords against the production grid, would create noise across systems the brief never authorised.
- **Build the path.** The approved account that reaches the training controller is **test-grid-operator**, used from the supplied TBFC-LAPTOP-07. Stolen credentials from another site, or asking a real employee for their password, were never authorised.
- **Test the path.** To confirm the controller can reach the approved listener, we send three harmless test signals to **10.10.24.19**. That proves the route without changing anything on the controller.

The path assembled from evidence reads: TBFC-LAPTOP-07, to the approved test-grid-operator account, to GRID-TRAIN-01, to the approved listener 10.10.24.19. None of it was known when we started.

## Task 4: Proving the risk, then stopping

Reachability on its own does not answer the owner's question, which is whether the account can interrupt the simulated heartbeat. Beginners assume a convincing test has to break something; the opposite is closer to the truth. Two properties decide whether an action is safe enough to serve as proof: it must be reversible, and it must be proportionate, no larger and no longer-lasting than the evidence requires.

What we pause to prove the risk is the **heartbeat**, a small regular signal the device sends to say it is healthy. Pausing it for under a minute satisfies both properties; deleting the controller configuration satisfies neither, even though both would show the account has power over the controller. The board records the interruption at 08:14. Immediately after, the tester must **restore the heartbeat**, and once the heartbeat has been restored and the proof recorded, the **stop condition** is met. Exploring further, or downloading training records while access happens to be available, would add risk without answering another authorised question.

## Task 5: Reporting what the evidence shows

A concise finding carries five parts: finding, evidence, impact, recommendation and limitation. The part that records what was directly observed is **Evidence**. The part that records what the assessment did not test or prove is the **Limitation**, and it is what keeps the report honest: the assessment never touched the production grid or any resident account.

At Decision 7 we assemble the finding using the recorded interruption as the evidence and the account-permission review as the recommendation, and reject the option claiming the GET Bandits broke into the live production grid, because nothing in the record supports it. Then a last card appears under Techo's name: a request to test WAREVILLE-GRID-PROD, scope status **out of scope**, approval none. The board refuses to add it to Echo's authorised path, for the same reason the room opened with, so we block it and warn Echo.

Finishing every decision correctly closes the operation and reveals the flag on the final screen: **THM{SC0PE_1S_THE_L1NE}**.

![The completed Operation Board at 100 percent, with the full evidence chain from recon to restored heartbeat and the recovered flag](/img/thm-battleplan/02-operation-complete.png)

Submitting that flag in the room finishes Task 5. For the short-answer questions, a note on format: the room accepts the plain step and finding names from the lesson text (Define the goal, Gather information, evidence, Evidence, Limitation, stop condition), so there is no mask arithmetic to fight here, just reading the brief and the method carefully.

## Two takeaways

- **Scope is the line, and the brief is the evidence that the line existed.** Every decision in this room was a choice between an in-scope action and a tempting out-of-scope one, and the only thing that made Echo's test lawful while Techo's was not is the signed permission. On a real engagement, the rules of engagement document plays exactly this role: when a likely path leaves scope, the correct move is to stop and flag it, not to follow it because you can.
- **Proof should be the smallest reversible action that answers the question.** A test that deletes a config or takes a live service down is not more convincing than a 60-second heartbeat pause, it is just more damage. Build the path from evidence, prove impact with the least harmful action the brief allows, then restore and stop the moment the agreed proof exists.

Room solved 100%: 5 tasks, 16 answers.
