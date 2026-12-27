---
title: "TryHackMe Crack The Hash Level 2: John Rules for Nine Hashes"
date: 2026-12-28T00:52:00+05:30
lastmod: 2026-12-28T00:52:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-cth2/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Password Attacks
  - password cracking
  - John the Ripper
  - Hashcat
  - hashes
  - mangling rules
  - wordlists
  - CeWL
  - rockyou

draft: false
description: "TryHackMe Crack The Hash Level 2 walkthrough: identify hashes with haiti, then crack nine passwords using John the Ripper rules, masks and custom wordlists."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Crack The Hash Level 2 |![Crack The Hash Level 2 room icon](https://cdn-images.tryhackme.com/room-icons/46d805a52e01a41ddbc06f161c76e696.jpeg)|

The first [Crack the hash](/post/tryhackme-crackthehash/) room could be finished with a search engine. This one cannot. **Crack The Hash Level 2** hands you nine hashes and a small website where nine people describe how they choose passwords, and your job is to turn each description into a wordlist and a rule. If you want the basics first, the [Password Cracking room](/post/thm-room-passwordcracking/) covers hash types and attack modes, and [Introduction to Wordlists](/post/thm-room-introductiontowordlists/) covers building the lists.

I cracked most of these first with Hashcat and a few small Python scripts on my Mac, then redid them as John the Ripper rules on the AttackBox. The screenshots show the John versions.

## Task 1: Introduction

A short note that this is the harder follow-up to Crack the hash. **No answer needed**.

## Task 2: Naming the hash with haiti

The room uses `haiti`, which prints the Hashcat mode and the John format next to each guess. That saves a lookup every time.

```bash
gem install haiti-hash
haiti 741ebf5166b9ece4cca88a3868c44871e8370707cf19af3ceaa4a6fba006f224ae03f39153492853
haiti 1aec7a56aa08b25b596057e1ccbcb6d768b770eaa0f355ccbd56aee5040e02ee
```

![haiti identifying RIPEMD-320 and listing Keccak-256 with its Hashcat and John codes](/img/thm-cth2/01-haiti.png)

The first hash is 80 hex characters, which is 320 bits, so it is **RIPEMD-320**. The second is 64 hex characters and fits a long list of algorithms. SHA-256 is at the top because it is the most common, but the question asks about Keccak-256: Hashcat mode **17800**, John format **raw-keccak-256**.

## Task 3: Finding wordlists with wordlistctl

`wordlistctl` searches and downloads wordlists by name. It is not on the AttackBox, so I cloned it.

```bash
git clone --depth 1 https://github.com/BlackArch/wordlistctl.git
pip3 install -r wordlistctl/requirements.txt
wordlistctl list -g usernames
```

![wordlistctl listing the usernames category with CommonAdminBase64 first](/img/thm-cth2/02-wordlistctl.png)

- Searching local archives instead of remote ones takes the **-l** option.
- After decompression, rockyou lives at **/usr/share/wordlists/passwords/rockyou.txt**.
- The first list in the usernames category is **CommonAdminBase64**.

One warning. The `fetch` term is a loose match, so `wordlistctl fetch -d names` started downloading every list with "names" anywhere in its title, including several huge username dumps. Use the full list name.

## Task 4: A first John rule

Rules let one small wordlist behave like a much bigger one. The room's example adds every two-digit ending to the 10,000 most common passwords. On the AttackBox, John reads local rules from `/usr/local/john/run/john-local.conf`.

```text
[List.Rules:THM01]
$[0-9]$[0-9]
```

![John the Ripper cracking the SHA1 hash with the THM01 rule](/img/thm-cth2/03-john-thm01.png)

`$X` means "append X", so two of them with digit ranges add 00 to 99. The password is **moonligh56**.

## Task 5: Building your own wordlist

**The dogs hash.** The room uses Mentalist, a GUI tool, to toggle letter case and swap `s` for `$` in a list of dog breeds. I read "toggle the case of one char of two" as alternating case and got nothing. The screenshot in the task says *Toggle: 2nd*, which means only the second character. That is one short John rule: `T1` toggles position 1 (counting from zero) and `ss$` replaces every `s` with `$`.

![John rule T1ss$ cracking the dog breed hash](/img/thm-cth2/04-dogs-rule.png)

The answer is **mOlo$$u$**, from the breed molossus.

**The CeWL question.** This one has aged. It asks for the last word CeWL collects from example.org, but that page has been rewritten since the room came out, and today the list ends in "Example". That does not fit the 11-character answer. I ran CeWL on a 2021 copy from the Wayback Machine instead. CeWL's order is not stable for words with equal counts, so my last word was different again, but the old page has only one 11-letter word: **information**.

**The PIN and letters hash.** The room builds a 1.64 GB file with TTPassGen by joining every 4-digit PIN to every 1 to 3 letter string. A mask does the same work without the file. The answer is 7 characters, so that is four digits, a dash and two letters:

```bash
hashcat -m 0 -a 3 e5b47b7e8df2597077e703c76ee86aee '?d?d?d?d-?l?l'
```

It cracks straight away: **1551-li**.

{{< ad >}}

## Task 6: Nine hashes, nine clues

The lab machine serves a site called Password advisor. Each page is a short chat between someone who needs a password and a "hacker" who suggests a mutation.

![Password advisor page suggesting a Mexican town name with leet substitutions](/img/thm-cth2/05-password-advisor.png)

### Advice 1 and 2: names with a border

John uses a son's name and Levy uses a daughter's, both with digits and symbols on the ends. The lists are `malenames-usa-top1000` and `femalenames-usa-top1000` from wordlistctl.

I did not know the pattern at first, so I let Hashcat try every mix of up to five digits and symbols, split in every way between front and back. That took 27 seconds for the daughter and 143 seconds for the son. Both turned out to be the most predictable shape there is: capital letter, digits, one symbol. As a John rule it is two lines and about three seconds.

```text
[List.Rules:Border]
c$[0-9]$[0-9]$[!@#$%&*?]
c$[0-9]$[0-9]$[0-9]$[0-9]$[!@#$%&*?]
```

![John border mutation rule cracking both name-based hashes](/img/thm-cth2/06-border-mutation.png)

Advice 1 is **Zachariah1234\*** and advice 2 is **Angelita35!**

### Advice 3: a Mexican town in leet

Charlotte is told to pick a town from a holiday in Mexico and swap letters for symbols. GeoNames publishes every place name per country, so I pulled the populated places out of the Mexico file, about 170,000 names.

```bash
curl -O https://download.geonames.org/export/dump/MX.zip && unzip MX.zip MX.txt
awk -F'\t' '$7=="P"{print $2"\n"$3}' MX.txt | sort -u > mx_places.txt
```

![John freak mutation rule cracking the Mexican town password](/img/thm-cth2/07-freak-mutation.png)

Swapping `a` for `@` and `o` for `0` gives **Tl@xc@l@ncing0**, the town of Tlaxcalancingo.

### Advice 4 and 6: case toggles and a phone number

David Guettapan wants a name-based password and is told to mix upper and lower case. `davidguettapan` has 14 letters, so there are only 16,384 versions, and John's built-in `NT` rule set walks through all of them. The answer is **DavIDgUEtTApAn**.

Crystal, from Sint Maarten, is told to use a phone number. The country code is +1 721 followed by seven digits, which is ten million candidates and under a second of work: **+17215440375**.

![John cracking the case mutation and the Sint Maarten phone number mask](/img/thm-cth2/08-case-and-phone.png)

### Advice 5: a song line, reversed

Jack loves Adele and is told to reverse the characters. The hint points at `lyricpass`, which scrapes lyrics into a wordlist. I took a shortcut: the answer format shows the length of all 14 words, and read backwards that pattern fits a line from the song *Remedy*. John's `r` rule does the reversing, and the MD5 confirmed it.

I am not printing the line here because it is a lyric. To solve it yourself, take the song's lines one per file line, keep the capital first letter, and run them through a rule that contains only `r`.

### Advice 7: the end of rockyou

Justin keeps a common password and only wants a better algorithm. The clues point at the SHA-3 competition with a Keccak joke. Keccak-512 (Hashcat 18000) and SHA3-512 (17600) use different padding, so they give different hashes for the same input. I tried Keccak first and it found nothing. SHA3-512 found **!@#redrose!@#**, at line 14,341,700 of rockyou's 14,344,391. If I had stopped the run early I would have missed it.

### Advice 8: repeat a word, hash it with BLAKE2

Robyn is told to pick a word from a linked page, repeat it 2 to 5 times, and hash it with something related to a SHA-3 finalist that ships in GNU coreutils. That is BLAKE2b, the successor to the finalist BLAKE and the algorithm behind `b2sum`. CeWL turned the page into 583 words, and John's `d` command doubles a word, so `dd` repeats it four times. The answer is **hackinghackinghackinghacking**.

![John cracking the SHA3-512 and BLAKE2b hashes](/img/thm-cth2/09-sha3-blake2.png)

If you prefer Hashcat, BLAKE2b is mode 600, and the hash needs a `$BLAKE2$` prefix before it will load.

### Advice 9: strong hash, weak password

Warren says a strong hash and a salt are enough and mutations are silly. The hash starts with `$6$`, so it is salted sha512crypt, which is slow on purpose. The answer format gives 8 characters, so I cut rockyou down to its 8-character entries, just under 3 million.

```bash
awk 'length($0)==8' rockyou.txt > rockyou8.txt
hashcat -m 1800 -a 0 h9.txt rockyou8.txt
```

At about 50,000 guesses per second it fell after 655,360 candidates: **kakashi1**.

## Task 7: About the author

A thank-you from noraj, the room's author. **No answer needed**.

![Crack The Hash Level 2 completed with 7 tasks and 570 points](/img/thm-cth2/10-room-complete.png)

## Two takeaways

**The wordlist matters more than the rule.** Every mutation in this room is one or two lines of John syntax. The real work was picking the right base: a names list, a country's place names, one web page, a phone prefix. On a real engagement, what you know about the person is worth more than a bigger GPU.

**Predictable changes do not make a weak password strong.** A capital at the front, digits, then a symbol at the end is the first thing a cracker tries. Warren's salted hash is the right way to store a password, but it only slowed the attack down. A password that is already in rockyou is gone either way.

One caveat: the answer format gives away each password's length, and I used that several times to cut the search. You will not have that on a real hash, so plan for longer runs.

Room solved 100%: 7 tasks, 33 answers.
