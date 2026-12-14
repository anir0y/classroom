---
title: "TryHackMe Sakura Room: OSINT From SVG Metadata to Home WiFi"
date: 2026-12-14T20:06:00+05:30
lastmod: 2026-12-14T20:06:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-sakura/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - osint
  - OSINT Dojo
  - metadata
  - GitHub
  - PGP
  - Etherscan
  - cryptocurrency
  - geolocation
  - WiGLE

draft: false
description: "TryHackMe Sakura Room walkthrough: an OSINT chain from SVG metadata to GitHub history, an Ethereum wallet, a renamed Twitter account and a home WiFi BSSID."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Sakura Room |![Sakura Room room icon](https://cdn-images.tryhackme.com/room-icons/9a365314266266592078724ce18b248b.png)|

Sakura Room is the OSINT Dojo's free challenge room on TryHackMe: an easy rated, standalone OSINT investigation with no VM, no AttackBox and no target IP. Everything you need is on the public internet. An attacker left one image behind, and the six tasks walk a single leaked username through GitHub, a PGP key, the Ethereum blockchain, Twitter, a dark web paste and a set of holiday photos, until you can name the city the attacker calls home. If you want a gentler warm-up first, my [Open House walkthrough](/post/thm-room-osint-aoc2026/) covers the same metadata-to-identity idea on a smaller scale.

Six tasks, fourteen answers, and a persona that is entirely fictional (the OSINT Dojo built every account for the room). I worked it from a terminal and a browser, and I have kept the parts that did not go cleanly: one recycled Twitter handle, one dead onion service, and one answer I could not reproduce live.

## Task 1: Ready to Begin

Housekeeping. The room explains that each section gives you some pretext and expects you to do the research yourself. The answer box wants the phrase from the hint: **Let's Go!**

## Task 2: The Image the Attacker Left Behind

The OSINT Dojo was breached, and the only artifact is an image the attacker dropped. The task links to it as an SVG.

![The attacker's You've Been Pwned letter, pink with a binary background](/img/thm-sakura/01-pwned-letter.png)

The binary in the background decodes to "A picture is worth 1000 words but metadata is worth far more", which is the room telling you to stop looking at the picture and start reading the file. An SVG is just XML, so there is no need for exiftool. Pull it down and grep for the fields Inkscape writes on export:

```bash
curl -s -o sakurapwnedletter.svg \
  "https://raw.githubusercontent.com/OsintDojo/public/3f178408909bc1aae7ea2f51126984a8813b0901/sakurapwnedletter.svg"
grep -oE 'export-filename="[^"]+"|docname="[^"]+"' sakurapwnedletter.svg

  # docname="pwnedletter.svg"
  # export-filename="/home/SakuraSnowAngelAiko/Desktop/pwnedletter.png"
  # export-filename="/home/sin/Desktop/OSINTDOJO/osintdojosticker.png"
```

Inkscape records the full path of the last PNG export, and a Linux home directory is named after the account. The attacker's username is **SakuraSnowAngelAiko**.

The second path (`/home/sin/...`) is a benign false positive: it belongs to an embedded OSINT Dojo sticker, so it is the room author's machine, not the attacker's. The mask is 19 characters, which fits only the first one.

## Task 3: One Username, Many Platforms

The attacker reuses the username, so the next step is to see where else it exists. GitHub has an account with exactly that name, and its public API answers without a login:

```bash
curl -s https://api.github.com/users/sakurasnowangelaiko
curl -s "https://api.github.com/users/sakurasnowangelaiko/repos?per_page=100"

  # login: sakurasnowangelaiko   name: Aiko   created_at: 2021-01-23T04:46:40Z
  # bitcoin, cpuminer, cpuminer-multi, ethminer, Mailpile, xmrig   (forks)
  # ETH, IO, PGP                                                   (their own)
```

Six of the nine repos are forks of miners and a mail client. The three the attacker created are the interesting ones, and `PGP` holds a single file called `publickey`. A PGP public key carries the owner's user ID inside it, and that is normally an email address. GnuPG can read it without importing anything into your keyring:

```bash
curl -s -o publickey https://raw.githubusercontent.com/sakurasnowangelaiko/PGP/main/publickey
gpg --show-keys --with-fingerprint publickey

  # pub   rsa3072 2021-01-23 [SC] [expired: 2023-01-22]
  #       A651 9F27 3BF8 8E91 26B0  F4C5 ECDD 0FD2 9411 0450
  # uid                      SakuraSnowAngel83@protonmail.com
  # sub   rsa3072 2021-01-23 [E] [expired: 2023-01-22]
```

The full email address is **SakuraSnowAngel83@protonmail.com**. The GitHub profile's email field is empty, so the key is the only place it leaks.

For the real name, the GitHub profile only gives a first name, "Aiko" (it shows up again as the mining worker ID in the next task). The room's intended route is a job site profile under the same username. I took the surname from a source the room hands you later instead: the Task 5 screenshot of the attacker's Twitter DM shows the display name in full. The attacker's real name is **Aiko Abe**, and the `**** ***` mask agrees.

## Task 4: What the Attacker Deleted

The attacker noticed the attention and started scrubbing the GitHub account. Git does not forget, though. Every repo keeps its history, so list the commits on the repos the attacker wrote:

```bash
curl -s "https://api.github.com/repos/sakurasnowangelaiko/ETH/commits"

  # d507757d5d  2021-01-23T20:45:39Z  Update miningscript
  # 5d83f7bb37  2021-01-23T20:44:57Z  Create miningscript
```

Two commits 42 seconds apart on a file called `miningscript` is somebody fixing a mistake. The current file is a harmless template, and the diff shows what it replaced:

```bash
curl -s https://raw.githubusercontent.com/sakurasnowangelaiko/ETH/5d83f7bb37/miningscript

  # stratum://0xa102397dbeeBeFD8cD2F73A89122fCdB53abB6ef.Aiko:pswd@eu1.ethermine.org:4444
```

![GitHub commit diff where the real stratum mining URL with the wallet address is replaced by a placeholder template](/img/thm-sakura/02-github-commit-diff.png)

A stratum URL for a mining pool is `wallet.worker:password@pool:port`, so one line answers two questions. The repo is named ETH and the address is a 42 character `0x` string: the cryptocurrency is **Ethereum** and the wallet address is **0xa102397dbeeBeFD8cD2F73A89122fCdB53abB6ef**. The pool hostname is already a strong hint for the next answer, but the question asks about a specific date, so confirm it on chain.

Any block explorer works. I pulled the transaction list from Blockscout's open API first, then opened the matching transaction on Etherscan for the labelled view:

```bash
A=0xa102397dbeeBeFD8cD2F73A89122fCdB53abB6ef
curl -s "https://eth.blockscout.com/api/v2/addresses/$A/transactions"
curl -s "https://eth.blockscout.com/api/v2/addresses/$A/token-transfers"

  # 2021-01-23T20:30:43Z  0xEA674fdDe7... (Ethermine) -> 0xa102397dbe...  0.050073 ETH
  # 2021-01-19T16:35:56Z  Tether USDT  0xa102397dbe... -> 0xE5f4990e19...  2595
  # 2021-01-18T10:56:38Z  Tether USDT  0xa102397dbe... -> 0xE5f4990e19...  4195
```

![Etherscan transaction dated Jan-23-2021 08:30:43 PM UTC with the sender address labelled Ethermine](/img/thm-sakura/03-etherscan-ethermine-payout.png)

The only transaction on January 23, 2021 UTC is a 0.05 ETH payout from the address Etherscan labels Ethermine. The mining pool is **Ethermine**.

The plain transaction list is all ETH, so the "other cryptocurrency" lives on the ERC-20 token transfers tab, which is easy to miss if you only read the default view:

![Etherscan ERC-20 token transfers for the wallet, every row is USDT moving in from exchanges and out again](/img/thm-sakura/04-etherscan-tether-transfers.png)

Every token transfer is USDT. The other cryptocurrency is **Tether**.

{{< ad >}}

## Task 5: The Taunt, a Renamed Account and a Paste

The attacker messages the OSINT Dojo on Twitter to gloat, and the room provides a screenshot of the DM.

![Twitter direct message from Aiko Abe, handle AikoAbe3, saying you won't catch me, I'm already heading back home](/img/thm-sakura/05-taunt-dm.png)

The handle in the screenshot is `@AikoAbe3`, but the question asks for the *current* handle, and this is where the room has aged. Opening that handle today lands on an unrelated account that joined in October 2022. The attacker persona renamed the account, the old handle was released, and somebody else picked it up. That account has nothing to do with the room, so leave it alone. It is a good reminder that a handle is not an identity: handles get recycled, account IDs do not.

Searching X for the old handle and for the name returned only noise, so I could not rediscover the renamed account from scratch. I took the current handle from what is publicly known about the room and then verified it on the profile itself, which is the step that matters. The profile joined in January 2021, uses the same face as the DM, and its newest post links itself to the old handle in the attacker's own words:

![The SakuraLoverAiko profile on X, joined January 2021, with a post saying Hi there, I'm AikoAbe3](/img/thm-sakura/06-twitter-profile.png)

The current Twitter handle is **SakuraLoverAiko**.

The account has eight posts. Two of them from January 24, 2021 set up the second question:

```text
Not too concerned about someone else finding them on the Dark Web.
Anyone who wants them will have to do a real DEEP search to find where I PASTEd them.

No more forgetting my APs when I get new phones!
```

The capitals spell out DeepPaste, a paste site on Tor, and the second post attaches a cropped screenshot with the paste's MD5 identifier:

![Cropped DeepPaste screenshot from the attacker's tweet showing a results hash and the title Regular WiFi and Passwords](/img/thm-sakura/07a-tweet-paste-hash.png)

The original onion service is gone, so there is nothing to visit over Tor any more. The OSINT Dojo keeps an archived screenshot of the paste in the same public GitHub repo the task images are served from (`OsintDojo/public`, file `deeppaste.png`). I have blanked the password column here:

![Archived DeepPaste entry listing saved WiFi networks, including City Free WiFi HIROSAKI_FREE_Wi-Fi and Home WiFi DK1F-G](/img/thm-sakura/07-deeppaste-wifi-list.png)

The attacker saved five networks. The home network's SSID is `DK1F-G`, and the city free WiFi line is worth writing down for the last task.

An SSID becomes a BSSID through WiGLE, the crowd-sourced wardriving database, and the hint says exactly that: register, then use Advanced Search. This is the one answer I did not reproduce live. WiGLE's search sits behind an account login and a CAPTCHA, and I did not create an account or automate past either. The value below is the documented one for this room and the grader accepted it, but treat it as taken from an external source, not from my own query. To reproduce it, sign in to WiGLE, open Advanced Search, put `DK1F-G` in the SSID field and read the BSSID column of the single result.

The BSSID for the home WiFi is **84:AF:EC:34:FC:F8**.

## Task 6: Following the Photos Home

The rest of the timeline is three photos from January 25, 2021, and each one answers a question.

**"Checking out some last minute cherry blossoms before heading home!"**

![Attacker's photo of cherry blossom trees beside a path, with a white obelisk on the horizon and a plane climbing in the sky](/img/thm-sakura/08-cherry-blossom-photo.jpg)

Ignore the blossoms and look at the horizon. The white obelisk in the centre is the Washington Monument, there are rail tracks and a river on the right, and a passenger jet is low in the sky on the left. That combination puts the camera in Long Bridge Park in Arlington, Virginia, looking across the Potomac, right under the departure path of Ronald Reagan Washington National. The closest airport is **DCA**.

**"My final layover, time to relax!"**

![Attacker's photo of a JAL First Class Lounge and Sakura Lounge sign with a Skytrax 5 star airline plaque](/img/thm-sakura/09-jal-lounge.jpg)

The sign reads JAL First Class Lounge and Sakura Lounge, so the layover is at a Japan Airlines hub. That leaves two candidates, because both Tokyo airports have a JAL First Class Lounge, and the three letter mask fits either. I did not settle it from the photo alone. The caption says *final* layover, so the next leg is a domestic hop, and JAL's domestic network (including its flights north to Aomori) runs out of Haneda, not Narita. Haneda was accepted first time: **HND**. If you are answering by elimination, Narita (NRT) is the one to rule out.

**"Sooo close to home! Can't wait to finally be back! :)"**

![Satellite map shared by the attacker showing northern Honshu with Sado island on the left and a large round lake in the centre](/img/thm-sakura/10-flight-map.jpg)

A satellite view with no labels. The island at top left with the pinched waist is Sado, which fixes the coast as Niigata and the view as northern Honshu. The large round lake in the middle of the frame, east of the long valley, is in Fukushima Prefecture. Compare it with any labelled map and it is **Lake Inawashiro**.

The final question asks which city the attacker considers home, and the hint says to use the whole investigation. The flight from Haneda is heading north past Fukushima, which narrows it to the Tohoku region but not to a city. The city comes from Task 5: the saved WiFi list contains `HIROSAKI_FREE_Wi-Fi` under "City Free WiFi", and nobody saves the municipal hotspot of a city they do not spend time in. Hirosaki is in Aomori Prefecture at the northern end of that flight path, and it is famous for its cherry blossom festival, which fits a persona named Sakura. Home is **Hirosaki**.

![TryHackMe completion banner: Great work, room completed, 6 completed tasks](/img/thm-sakura/11-room-complete.png)

## Takeaways

1. **Deleting is not the same as removing.** Every pivot in this room came from something the attacker thought was gone or harmless: an export path inside an SVG, an email inside a PGP key, a wallet overwritten 42 seconds later in git history, a renamed Twitter account that still introduced itself by its old handle. When you publish a file, strip its metadata; when you leak a secret into git, rotate it, because rewriting the file leaves the old commit one click away.
2. **Verify the pivot, not just the lead, and say what you could not confirm.** The old Twitter handle now belongs to a stranger, the paste site is offline, and the BSSID lookup needs an account. A real investigation has the same gaps. Tie each new account back with something the subject wrote, keep archived copies of evidence that can vanish, and label anything you took from a secondary source so the next reader knows how much weight it carries.

Room solved 100%: 6 tasks, 14 answers.
