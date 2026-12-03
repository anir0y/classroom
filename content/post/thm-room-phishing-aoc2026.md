---
title: "TryHackMe Gone Phishing: Spot Phishing Emails in AoC 2026 Day 3"
date: 2026-12-03T22:35:00+05:30
lastmod: 2026-12-03T22:35:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-gonephish/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Advent of Cyber 2026
  - phishing
  - social engineering
  - email security
  - lookalike domains
  - business email compromise
  - blue team

draft: false
description: "TryHackMe Gone Phishing walkthrough: Advent of Cyber 2026 Day 3 on how to spot phishing emails, lookalike domains, hover checks and the Wareville inbox flag."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Gone Phishing |![Gone Phishing room icon](https://cdn-images.tryhackme.com/room-icons/62ff64c3c859dc0042b2b9f6-1795516329746)|

Gone Phishing is Day 3 of Advent of Cyber 2026, a beginner walkthrough on phishing. McSkidy wakes up to an empty Wareville: every resident got the same "fully paid December off" email, believed it, and left. The room explains why phishing works on people rather than software, teaches a short checklist for reading a suspicious email, and then sits you in McSkidy's chair with a simulated inbox called Wareville Mail. Classify every message correctly and the inbox hands over the flag. Day 2 was password security, covered in my [Key Under the Mat walkthrough](/post/thm-room-passwordsecurity-aoc2026/), and Day 1 was the account audit in [Who's Home](/post/thm-room-useraccounts-aoc2026/).

Wareville Mail is a static site (View Site button), so there is no VM, no AttackBox and no VPN. Everything runs in a browser tab.

## Task 1: The Empty Town

Story setup only. McSkidy reads the same email as everyone else, runs a few checks, and stays. No answer needed, just click Check.

## Task 2: Why Phishing Works

The task opens with a real case: between 2013 and 2015 a man in Lithuania got Google and Facebook to wire more than 120 million dollars by registering a company with the same name as a real hardware supplier and emailing believable invoices to the staff who paid that supplier. No firewall was touched. That is the point of the task: phishing is persuasion, not hacking.

- Tricking a person into acting, instead of breaking into software, is **social engineering**.
- The Wareville email tells readers to act before the offer disappears. That time pressure is **urgency** (the other two levers the room names are authority and a tempting offer).
- The fraud reached the people who paid invoices, never the security team, so phishing targets **people** rather than machines.

That last one cost me two tries. The mask says one word, plural, "the opposite of machines", and an earlier attempt had already burned `user`. I then tried `humans`, which was also rejected. The task text literally says social engineering is "the art of manipulating people rather than machines", and **people** is what the checker wants. When a fill-in-the-blank question paraphrases a sentence from the task, search the task for the sentence before guessing synonyms.

## Task 3: Reading the Red Flags

This is the checklist the rest of the room depends on, worked in a fixed order:

1. **Sender.** Expand the display name to see the real address. "TBFC HR" in the name means nothing if the address belongs to a stranger.
2. **Domain.** Compare the domain letter by letter against `wareville.thm`. Attackers register near misses like `wareviIle.thm` (capital I for lowercase l), `wareville-hr.thm` (added word) or `warevile.thm` (dropped letter).
3. **Link.** Preview where a link really goes before clicking it.
4. **Content.** Weigh the greeting, the urgency and the offer. "Dear Customer" plus a deadline plus something free is a pattern.
5. **Verify.** If a request is unexpected, confirm it some other way.

Answers:

- On a desktop you preview a link's true destination by resting the mouse on it, so the answer is **hover** (on a phone it is a long-press).
- An address ending in `@wareviIle.thm` is a **lookalike domain**.
- Confirming an unexpected request through a separate, trusted route (calling a number you already know, not the one in the email) is a **second channel**.

## Task 4: The Verdict in Wareville Mail

The View Site button opens Wareville Mail. The intro states the one rule that matters: every real TBFC email comes from `wareville.thm`, and anything else is suspect. You get two lives, so two wrong calls end the run.

![Wareville Mail intro screen: every real TBFC email comes from wareville.thm, two lives](/img/thm-gonephish/01-wareville-mail-intro.png)

My run drew 11 emails from the pool. Each one starts with the sender collapsed, so the first click is always the arrow next to the display name to reveal the real address. The first email, an office supplies delivery note from TBFC Facilities, expands to `facilities@wareville.thm`, the genuine domain, and the button text matches its destination.

![TBFC Facilities email expanded to show facilities@wareville.thm, a legitimate sender](/img/thm-gonephish/02-facilities-real-sender.png)

Marking it **Legitimate** is correct, and the feedback panel explains why. This one is a deliberate control: same "delivery confirmation" theme as the parcel scams, but no fee, a real order and the real domain.

![Correct verdict panel for the Facilities email explaining why it is safe](/img/thm-gonephish/03-facilities-verdict.png)

Email 3 is the interesting kind. Priya Nadar writes "Hi again" under a `Re: Invoice Follow-Up` subject, asking for an invoice approval today. Expanding the sender shows `priya.nadar@wareville-finance-team.net`, a domain that only looks like ours.

![Priya Nadar invoice email from wareville-finance-team.net, a lookalike domain with a fake reply thread](/img/thm-gonephish/04-priya-lookalike-sender.png)

![Phishing verdict for the invoice follow-up: fake Re: thread, lookalike domain, approval via email link](/img/thm-gonephish/05-priya-verdict.png)

That is the same play as the Google and Facebook fraud from Task 2: a payment request that looks like routine work. The rest of the run, in order:

```text
  # email                               real sender                              verdict
  1 TBFC Facilities, supplies delivery    facilities@wareville.thm                 Legitimate
  2 TBFC IT Support, password expiry      it-support@wareville.thm                 Legitimate
  3 Priya Nadar, Re: Invoice Follow-Up    priya.nadar@wareville-finance-team.net   Phishing
  4 TBFC Perks Membership suspended       billing@tbfc-perks-reactivate.net        Phishing
  5 TBFC Rewards, World Cup fan bundle    promo@fanbundle-rewards.info             Phishing
  6 Wareville Parcel Post, track order    tracking@parcel-post-updates.info        Phishing
  7 TBFC Cloud Drive, 250GB upgrade       sales@cloud-storage-upgrade.web.id       Phishing
  8 Alicia Moreno, 1:1 invite             alicia.moreno@wareville.thm              Legitimate
  9 Diane Okafor CFO, quick favor         diane.okafor.cfo@outlook-mail.thm        Phishing
 10 TBFC Cloud Drive, account blocked     alerts@wareviIle.thm                     Phishing
 11 Wareville Townhall, paid December     townhall@warevile.thm                    Phishing
```

Two are worth calling out. Email 2 is a password expiry warning, which is the most common phishing subject there is, but it comes from the real domain, addresses McSkidy by name and links to `wareville.thm/account/password`. Urgency alone does not make an email malicious. Email 9 is classic business email compromise: the "CFO" wants gift cards, today, and asks you to keep it quiet, from a free webmail address.

![CFO gift card request from diane.okafor.cfo@outlook-mail.thm asking to keep it between us](/img/thm-gonephish/06-cfo-gift-card-bec.png)

{{< ad >}}

The last email is the one that emptied Wareville. Townhall offers the entire December off, fully paid, and asks you to confirm before Friday.

![The paid December off email from townhall@warevile.thm with a Confirm My Holiday button](/img/thm-gonephish/07-townhall-paid-december.png)

The sender is `townhall@warevile.thm`, one `l` short. The feedback adds what hovering the button would have shown: "Confirm My Holiday" points at `tbfc-holiday-2026.thm`, a domain TBFC has never used.

![Phishing verdict for the townhall email: dropped letter in warevile.thm and a mismatched link](/img/thm-gonephish/08-townhall-verdict.png)

Eleven for eleven, both lives intact, and the inbox prints the flag:

![You Held The Line screen showing the THM flag](/img/thm-gonephish/09-flag.png)

The flag is **THM{wareville_mcskidy_last_line_of_defense}**. I also confirmed it against the app bundle before submitting: the React build stores it as a base64 `atob(...)` literal that only renders on the win screen.

```bash
  # pull the bundle and decode the stored flag
curl -s https://static-labs.tryhackme.cloud/apps/aoc-26-day-3-phish/ | grep -o 'assets/index-[^"]*\.js'
curl -s https://static-labs.tryhackme.cloud/apps/aoc-26-day-3-phish/assets/index-BqO19Em-.js \
  | grep -oE 'atob\("[A-Za-z0-9+/=]+"\)' | cut -d'"' -f2 | base64 -d
  # THM{wareville_mcskidy_last_line_of_defense}
```

The same bundle holds the whole pool of 24 emails (8 real, 16 phishing) with an `isPhishing` field on each, and every legitimate one comes from exactly `@wareville.thm`. So the single rule on the intro screen really is enough to clear the game, and the rest of the checklist is what you need for real inboxes where the rule is not that clean.

The final question just points at further reading (Phishing Basics, Phishing Analysis Fundamentals, Phishing Emails in Action) and needs only a Check click.

## Takeaways

- **Read the address, not the name.** Every phishing email in this inbox wore a TBFC display name. The real domain gave each one away: an added word, a swapped letter, a dropped letter, or a free webmail account. Expanding the sender takes one click and settles most cases.
- **Urgency is a signal to slow down, not a verdict.** The password expiry notice was urgent and legitimate; the CFO favor was urgent and fake. What separates them is the sender, the link destination, and whether you can confirm the request through a second channel you already trust.

Room solved 100%: 4 tasks, 9 answers.
