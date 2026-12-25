---
title: "TryHackMe Carnage: Cobalt Strike C2 Wireshark Analysis"
date: 2026-12-25T11:26:00+05:30
lastmod: 2026-12-25T11:26:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-carnage/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Wireshark
  - tcpdump
  - Cobalt Strike
  - C2
  - malspam
  - PCAP analysis
  - network forensics

draft: false
description: "TryHackMe Carnage walkthrough: Wireshark analysis of a macro infection, from the zip download to two Cobalt Strike C2 servers, POST beacons and SMTP malspam."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Carnage |![Carnage room icon](https://cdn-images.tryhackme.com/room-icons/6ba48271aa3457f8488e1029031ed058.png)|

Carnage is a Medium defensive room built on one packet capture. Eric Fischer in Purchasing at Bartell Ltd opened a Word attachment from a known contact and clicked **Enable Content**. The endpoint agent flagged suspicious outbound connections, and the pcap from the network sensor lands on your desk. The capture was recorded and shared by Brad Duncan, so this is real malware traffic: do not browse to any domain or IP below.

If you want a gentler start, the [Wireshark day of Advent of Cyber 2026](/post/thm-room-networktrafficanalysis-aoc2026/) covers filters and Follow Stream. [Warzone 1](/post/thm-room-warzoneone/) is a similar C2 triage with Brim and Suricata.

## Task 1: Read the scenario and open the capture

The lab VM opens in Split View with `carnage.pcap` (70,873 packets) in the Analysis folder on the desktop. One setting saves a lot of trouble: **View > Time Display Format > UTC Date and Time of Day**. Two answers are UTC timestamps, and the default column shows seconds since the start of the capture.

The VM has Wireshark and `tcpdump` but no `tshark` on the path. I wrote a short Python script there to print one line per HTTP message, TLS server name, DNS query and `MAIL FROM`, then confirmed the findings in Wireshark.

## Task 2: Follow the infection through the traffic

### The zip download

The first HTTP request to the malicious host stands alone:

```
http.request && ip.addr == 85.187.128.24
```

![Wireshark showing the GET request for documents.zip at 16:44:38 UTC](/img/thm-carnage/01-zip-download.png)

- First HTTP connection to the malicious IP: **2021-09-24 16:44:38**
- Zip file downloaded: **documents.zip**
- Domain hosting it, from the Host header: **attirenepal.com**

You do not need to extract the zip to see what is inside. A zip stores each member name in clear text right after the `PK` signature, so the response bytes give it away, along with the server headers:

```bash
tcpdump -r carnage.pcap -A 'src host 85.187.128.24 and tcp port 80' \
  | grep -aiE '^(server|x-powered|content-disp)|chart' | cut -c1-60
```

![Terminal output with the LiteSpeed and PHP headers, the xls name inside the zip, TLS server names and the Go Daddy certificate strings](/img/thm-carnage/02-headers-sni-cert.png)

- File inside the zip: **chart-1530076591.xls**
- Web server: **LiteSpeed**
- Version: **PHP/7.2.34**

The version question is worded loosely. LiteSpeed never reports its own version here, and the mask (`***/*.*.**`) only fits the `x-powered-by` header, which is the PHP version.

### Three more download domains over HTTPS

The hint narrows the window to 16:45:11 through 16:45:30. The payloads are encrypted, but the TLS Client Hello still names the server. Five names appear in that window. Two are Microsoft telemetry and push notification hosts, which leaves **finejewels.com.au, thietbiagt.com, new.americold.com**.

The certificate sent by the first domain is readable in the handshake as well. Its issuer is Go Daddy Secure Certificate Authority, so the answer is **GoDaddy** (one word, per the mask).

{{< ad >}}

### The Cobalt Strike servers

Once the bad IPs are known, one DNS filter ties each address to its name and gives a tidy timeline:

![Wireshark DNS responses mapping the malicious IP addresses to their domains in time order](/img/thm-carnage/03-malicious-dns.png)

Two addresses stand out after the initial download, both contacted over and over:

- `185.125.204.174`: repeated TLS sessions on port 8080, then 443, from 16:53:24. Some carry the server name `securitybusinpuff.com` and some carry none.
- `185.106.96.158`: plain HTTP on port 80 from 16:55:08, with the same long `/gscp.R/` URI every four or five seconds at its busiest.

![Repeated 569 byte GET requests to 185.106.96.158 a few seconds apart, a beaconing pattern](/img/thm-carnage/04-cobalt-strike-beacon.png)

- Cobalt Strike IPs, in order: **185.106.96.158, 185.125.204.174**
- Host header for the first: **ocsp.verisign.com**
- Real domain of the first, from DNS: **survmeter.live**
- Domain of the second: **securitybusinpuff.com**

The Host header is the best detail in the room. The beacon claims to be a certificate status check to Verisign, but DNS shows the address belongs to `survmeter.live`. The room suggests confirming both IPs in the VirusTotal Community tab. I picked them from the beaconing and the header mismatch, and the room accepted them, so I did not run that lookup. In a real case, do it: beaconing proves automation, not which framework is behind it.

### Post-infection traffic

Filtering on POST requests exposes a separate check-in channel:

```
http.request.method == POST
```

![The first POST to maldivehost.net, 281 bytes long, with the URI starting zLIisQRWZI9](/img/thm-carnage/05-post-c2.png)

- Domain: **maldivehost.net**
- First eleven characters sent: **zLIisQRWZI9** (the first folder of the URI, not the POST body)
- Length of the first packet: **281**
- Server header: **Apache/2.4.49 (cPanel) OpenSSL/1.1.1l mod_bwlimited/1.4**

These POSTs start at 16:46:16 and repeat about every 25 seconds, well before either Cobalt Strike server appears.

### The IP check and the malspam

Malware often asks a public service for the victim's external address. Filtering DNS for `ipify` finds it:

![DNS queries for api.ipify.org, the first at 17:00:04 UTC](/img/thm-carnage/06-ipify-dns.png)

- Time of the first query: **2021-09-24 17:00:04**
- Domain: **api.ipify.org**

About a minute later the host starts talking to mail servers:

```
smtp.req.parameter contains "FROM"
```

![Five MAIL FROM commands, the first from farshin@mailfa.com](/img/thm-carnage/07-mail-from.png)

The first sender is **farshin@mailfa.com**. For the last question, filter on `smtp` alone and read the Displayed counter in the status bar: **1439** packets.

![Wireshark status bar showing 1439 packets displayed for the smtp filter](/img/thm-carnage/08-smtp-count.png)

The filter matters here. `tcp.port == 25` would also count handshakes, bare ACKs and the encrypted mail sessions, so it gives a different number.

## What to take away

1. **Compare the Host header with DNS.** A request can claim any Host it likes. When the destination IP was resolved from a different name, or the claimed name was never looked up, you have a strong lead that needs no decryption.
2. **Encrypted traffic still talks.** Server names, certificates, timing and packet sizes were enough to find three download sites and a C2 server without reading a single encrypted byte.

Room solved 100%: 2 tasks, 20 answers.
