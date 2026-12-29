---
title: "TryHackMe Masterminds: Emotet, RedLine and Phorpiex in Brim"
date: 2026-12-29T08:49:00+05:30
lastmod: 2026-12-29T08:49:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-masterminds/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Brim
  - Zeek
  - Suricata
  - PCAP analysis
  - network forensics
  - OSINT
  - VirusTotal
  - Emotet
  - RedLine Stealer
  - Phorpiex

draft: false
description: "TryHackMe Masterminds walkthrough: use Brim, Zeek logs and Suricata alerts to trace Emotet, RedLine Stealer and Phorpiex through three packet captures."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Masterminds |![Masterminds room icon](https://cdn-images.tryhackme.com/room-icons/03fe1b480ba9d32b7065f2dda0bf4fba.png)|

**Masterminds** is a Medium defensive room with three packet captures, one for each compromised machine in the Finance department at Pfeffer PLC. The briefing suspects phishing and an infected USB drive. For each capture you find the victim, follow what it talked to, and put a name to the malware.

It pairs well with [Warzone 1](/post/thm-room-warzoneone/), which also uses Brim and Suricata, and with [Carnage](/post/thm-room-c2carnage/), which works through a similar infection in Wireshark. These are real malware domains, so look them up on VirusTotal or URLhaus and never visit them.

## Task 1: Load the captures in Brim

The VM opens in Split View with Brim on the desktop and the captures in `/home/ubuntu/Desktop/PCAPs`. Click **Choose Files**, pick a capture, and Brim runs Zeek and Suricata over it. From then on you query logs (`conn`, `dns`, `http`, `files` and alerts) instead of scrolling through packets. The VM has the older 0.25 release; the project has since been renamed Zui.

If Brim opens with **Connection Error**, its local data service is still starting. Wait a few seconds and press **Retry**.

The same tools work from the terminal, which is handy for long tables:

```bash
  # Brim ships zq, brimcap, Zeek and Suricata in its own folder
export PATH=$PATH:/opt/Brim/resources/app.asar.unpacked/zdeps
  # without this line Suricata fails, because it tries to write its config into /opt
export BRIM_SURICATA_USER_DIR=$HOME/.config/Brim/suricata
brimcap analyze ~/Desktop/PCAPs/Infection1.pcap > i1.zng
zq -f table '_path=="http" | sort ts | cut host,uri,status_code' i1.zng
```

The query language is the same in both places.

## Task 2: Infection 1, seven download sites in 14 seconds

One query answers most of this task:

```
_path=="http" | sort ts | cut id.orig_h,id.resp_h,host,status_code,response_body_len,uri
```

![Brim table of eight HTTP requests from 192.168.75.249, with catzx.exe on hdmilg.xyz, two 404 replies and one 1,309 byte reply](/img/thm-masterminds/01-infection1-http.png)

- Victim: **192.168.75.249**
- Hosts that returned 404: **`cambiasuhistoria.growlab.es,www.letscompareonline.com`**
- Host and IP behind the 1,309 byte reply: **`ww25.gocphongthe.com,199.59.242.153`**
- URI requested on `bhaktivrind.com`: **/cgi-bin/JBbb8/**
- Malicious server and executable: **185.239.243.112,catzx.exe**

The order tells the story. The victim asks `hdmilg.xyz` for `catzx.exe` at 20:36:47. Five minutes later it works through seven other hosts in 14 seconds, two of which do not even resolve. That fits a malicious document running down a list of fallback download links. Neither `200` reply delivered a program: Zeek's `files` log types both as `text/html`, and a `ww25.` host with a `subid1` parameter is the usual look of a parked domain.

### The DNS count, and a typo in the question

```
_path=="dns" | count() by query | sort -r count
```

![Brim DNS counts for Infection 1, with CAB.MYKFN.COM queried six times and cab.mykfn.com once](/img/thm-masterminds/02-infection1-dns.png)

The question asks about `cab[.]myfkn[.]com`, but the capture has `cab.mykfn.com`. Search for the room's spelling and you find nothing. Add the uppercase row (6) and the lowercase row (1) to get **7**.

They are not seven separate lookups, though. The lowercase one is a normal DNS query that failed with NXDOMAIN. The six uppercase ones are NetBIOS name queries on port 137 that share a single transaction ID. That is Windows retrying one name: three times to the DNS server, then three times by broadcast.

### Naming the malware

Search one of the 404 domains on VirusTotal and open the **Community** tab. For `cambiasuhistoria.growlab.es`, two comments point to Emotet indicator lists from January 2021, so the malware is **Emotet**.

![VirusTotal Community tab for cambiasuhistoria.growlab.es with two comments tagged emotet](/img/thm-masterminds/03-virustotal-emotet.png)

## Task 3: Infection 2, RedLine Stealer from a .top domain

```
_path=="http" | sort ts | cut ts,id.orig_h,id.resp_h,method,host,uri,user_agent
```

![Brim table for Infection 2 with one GET for apines.exe using the AutoHotkey user agent, then three POSTs one minute apart](/img/thm-masterminds/04-infection2-http.png)

- Victim: **192.168.75.146**
- IP that received the POST requests: **5.181.156.252**
- Number of POSTs: **3**, one minute apart
- Domain the binary came from: **`hypercustom.top`**
- Full URI of the binary: **/jollion/apines.exe**
- IP of that domain: **45.95.203.28**

Look at the user agent as well. `AutoHotkey` means a script fetched the file, not a browser, and Suricata has a rule for exactly that:

```
event_type=="alert" | sort ts | cut src_ip,dest_ip,dest_port,alert.category,alert.signature
```

![Four Suricata alerts for Infection 2, two of them in the category A Network Trojan was detected](/img/thm-masterminds/05-infection2-alerts.png)

Both "A Network Trojan was detected" alerts have the same source and destination: **192.168.75.146,45.95.203.28**.

One trap if you build a timeline: Suricata stamps those two alerts at 20:20:01, while Zeek logs the request at 20:19:35. Take your times from the `http` log.

{{< ad >}}

### RedLine or Raccoon?

The answer mask is two words of seven letters. That fits both RedLine Stealer and Raccoon Stealer, so look it up. URLhaus showed me a CAPTCHA before the host page, so use a normal browser and search for `hypercustom.top`:

![URLhaus entry for hypercustom.top listing five malware URLs, all tagged RedLineStealer, including jollion/apines.exe](/img/thm-masterminds/06-urlhaus-redline.png)

All five malware URLs on that host carry the `RedLineStealer` tag, including the exact file from this capture. The answer is **RedLine Stealer**.

Raccoon would not have been a silly guess. Less than five seconds before the download, the victim opens a TLS connection to `telete.in`. Sophos [describes Raccoon Stealer](https://www.sophos.com/en-us/blog/trash-panda-as-a-service-raccoon-stealer-steals-cookies-cryptocoins-and-more) reading its server address from a Telegram channel, and the channel in its sample was on that site. A URLhaus tag describes one file. It does not promise that the file was the only malware on the machine, so in a real case I would report both leads.

## Task 4: Infection 3, the Phorpiex worm

```
_path=="http" uri matches *.exe | sort ts | cut ts,id.orig_h,id.resp_h,host,uri
```

![Brim table of fifteen exe requests from 192.168.75.232, five each to efhoahegue.ru, afhoahegue.ru and xfhoahegue.ru](/img/thm-masterminds/07-infection3-exe.png)

- Victim: **192.168.75.232**
- C2 domains, earliest first: **`efhoahegue.ru,afhoahegue.ru,xfhoahegue.ru`**
- Their IP addresses: **162.217.98.146,199.21.76.77,63.251.106.25**
- Binaries requested from the first domain: **5**
- User agent: **Mozilla/5.0 (Macintosh; Intel Mac OS X 10.9; rv:25.0) Gecko/20100101 Firefox/25.0**

That user agent is a gift. The same machine also sends `Microsoft-CryptoAPI/10.0` and gives its DHCP name as `DESKTOP-PC79AQK`. A Windows desktop that claims to be Firefox 25 on a Mac is using a hard-coded string, and that makes an easy hunting rule.

### Two more DNS counts

```
_path=="dns" query matches *fhoahegue.ru | sort ts | cut ts,id.orig_h,id.orig_p,query,rcode_name,answers,trans_id
```

![Brim DNS rows for the fhoahegue.ru names, each lookup appearing twice with the same source port and transaction ID](/img/thm-masterminds/08-infection3-dns.png)

The first domain appears **2** times. For the total number of DNS records, count by log type:

```
count() by _path | sort -r count
```

![Brim record counts by log type for Infection 3, with dns at 986](/img/thm-masterminds/09-infection3-activity.png)

The total is **986**.

Both answers count log rows. The two `efhoahegue.ru` rows share a source port and a transaction ID and sit 35 ms apart, so they are one lookup recorded twice. Group the 986 rows by client, port, server, ID and name, and 407 distinct lookups remain.

The same table shows names the HTTP view cannot. `rfhoahegue.ru` and `tfhoahegue.ru` never resolved, and the victim tried all five names under `.su` too. If you were blocking this, you would block the pattern and not just three domains.

### Naming the worm

The VirusTotal Community tab for `efhoahegue.ru` calls it Phorpiex C2 and links to a ThreatFox entry:

![VirusTotal comment describing efhoahegue.ru as Phorpiex C2 with a ThreatFox link](/img/thm-masterminds/12-virustotal-phorpiex.png)

Phorpiex is the usual spelling, but it has eight letters and the mask wants nine. The room expects **Phorphiex**.

## Did anything actually download?

The questions say these victims downloaded programs. The captures do not show that. Look at the byte counts:

```
_path=="conn" service=="http" | sort ts | cut ts,id.resp_h,orig_bytes,resp_bytes,conn_state,history
```

![Brim connection table for Infection 3 with zero response bytes on every exe request](/img/thm-masterminds/10-infection3-zero-bytes.png)

All 15 `.exe` requests in Infection 3 got zero bytes back. Each connection waited about 32 seconds before the victim reset it:

![Terminal output listing the user agents sent by 192.168.75.232 and a duration of 32.1 to 32.9 seconds across 15 empty connections](/img/thm-masterminds/13-infection3-user-agent.png)

The requests for `catzx.exe` and `apines.exe` in the other two captures also got zero bytes, and none of the three captures has a Windows executable in its `files` log.

For Infection 3, Suricata offers a reason:

```
alert.severity==1 | count() by src_ip,dest_ip,alert.signature | sort -r count
```

![Suricata severity 1 alerts for Infection 3, including an AnubisNetworks sinkhole cookie from all three C2 addresses](/img/thm-masterminds/11-infection3-sinkhole.png)

All three C2 addresses sent back an AnubisNetworks sinkhole cookie. That strongly suggests researchers already controlled the domains when this traffic was recorded. The machine was infected and calling home, but the attacker was no longer the one answering.

For the other two, the captures alone cannot say whether the server never replied or the payload was removed before the files were shared. "Requested" is as far as the evidence goes.

## What to take away

1. **A request is not a download.** Check `resp_bytes` and the `files` log before you write "downloaded" in a report. It changes the severity, and it changes what you look for on the endpoint.
2. **Count events, not log rows.** The answers 7, 2 and 986 are all row counts. When the real number of lookups matters, group by source port and transaction ID first.

Room solved 100%: 4 tasks, 24 answers.
