---
title: "TryHackMe Investigating Windows 2.0: WMI Backdoor, Loki and YARA"
date: 2026-12-10T21:26:00+05:30
lastmod: 2026-12-10T21:26:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-investigatingwindows2/00-thumbnail.png

categories:
  - TryHackMe

tags:
  - tryhackme
  - thm
  - rooms
  - DFIR
  - Windows Forensics
  - WMI persistence
  - Sysinternals
  - Procmon
  - Loki
  - YARA
  - Blue Team

draft: false
description: "TryHackMe Investigating Windows 2.0 walkthrough: trace a WMI backdoor, catch short-lived processes in Procmon, read a Loki scan and finish a YARA rule."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Investigating Windows 2.0 |![Investigating Windows 2.0 room icon](https://cdn-images.tryhackme.com/room-icons/355f44b808c9981ee344fd9a32738eb3.png)|

Investigating Windows 2.0 is the medium-difficulty sequel to [Investigating Windows](/post/investigatingwindows/). The first room was a quick look at accounts and scheduled tasks. This one hands you the same compromised server and asks for the deeper story: where the attacker persisted, why your favourite analysis tool dies the moment it opens, what keeps flashing on screen every couple of minutes, and what a Loki scan makes of the disk. It ends with a YARA rule you have to finish yourself, which pairs nicely with [Threat Hunting With YARA](/post/thm-room-threathuntingwithyara/).

The room is a single task with 30 questions, so I have split the walkthrough into the five stages the questions follow. The target is `MACHINE_IP` throughout and the RDP credentials come from the task text.

## Task 1: Getting a workable session on the box

The server only exposes RDP. I checked the usual remote management ports from the TryHackMe AttackBox first, hoping for WinRM or SMB so I could skip the GUI.

```
  # from the AttackBox
  135  closed
  445  closed
  3389 open
  5985 closed
```

So RDP it is. I ran `xfreerdp` on the AttackBox with a redirected drive (`/drive:share,/root/share`) and drove the session with `xdotool`. The redirected drive matters: anything the Windows side writes to `\\tsclient\share` lands on the AttackBox, which gives you a clean way to pull logs off the server instead of squinting at a remote desktop. Every screenshot below is the real RDP session.

## Task 1: Persistence in a scheduled task and the registry

Start with the cheap wins: scheduled tasks outside the `\Microsoft\` tree, and the autorun keys.

```
  # Get-ScheduledTask, non-Microsoft paths, trimmed to the interesting rows
  \Clean file system | C:\TMP\nc.ps1 -l 1348
  \falshupdate22     | powershell.exe -WindowStyle Hidden -nop -c ""
  \GameOver          | C:\TMP\mim.exe sekurlsa::LogonPasswords > C:\TMP\o.txt
  \check logged in   | "C:\Program Files (x86)\Internet Explorer\iexplore.exe"
  \update windows    | "C:\Program Files (x86)\Internet Explorer\ieinstal.exe"

  # HKLM\Software\Microsoft\Windows\CurrentVersion\Run
  UpdateSvc : C:\TMP\p.exe -s \\10.34.2.3 'net user' > C:\TMP\o2.txt
```

`GameOver` runs a renamed Mimikatz every five minutes and dumps logon passwords to a text file. The Run key holds a PsExec-style lateral movement command, but that is not the one the first question wants. The question asks for the registry key holding the same command as a scheduled task, and that lives in a less famous autorun location: the per-user logon script.

![reg query showing UserInitMprLogonScript holding the mim.exe sekurlsa command, plus the root scheduled task list](/img/thm-investigatingwindows2/01-logon-script-and-tasks.png)

The registry key with the same command as the scheduled task is **HKCU\Environment\UserInitMprLogonScript**. Two small honesty notes here. The answer mask shows 21 characters for the last segment and the value name is 22, yet the grader takes it. And `GameOver` is missing from the task list in that screenshot because of something I did, which I will come back to in the Procmon section.

## Task 1: The WMI subscription that kills Process Explorer

The second question asks which analysis tool closes the moment you launch it. You could find out by double-clicking things, but the mechanism is more interesting than the symptom, and the mechanism is a WMI permanent event subscription. Three classes in `root\subscription` describe it: a filter (the trigger), a consumer (the action) and a binding that joins them.

![PowerShell output listing the WMI event filters and the filter to consumer bindings in root\subscription](/img/thm-investigatingwindows2/02-wmi-subscriptions.png)

The `ProcessStartTrigger` filter fires on a specific process name, so the tool that closes immediately is **procexp64.exe**, and the full WQL query is **SELECT * FROM Win32_ProcessStartTrace WHERE ProcessName = 'procexp64.exe'**. It is bound to a consumer called `KillProcess`, an `ActiveScriptEventConsumer` whose embedded script looks up the new process ID and calls `Terminate()`. The script language is **VBScript**.

I wanted proof rather than inference, so I started Process Explorer with a process trace running.

![Start-Process procexp64.exe followed by Get-Process failing because the process is already gone](/img/thm-investigatingwindows2/03-procexp64-killed.png)

```
  # Win32_ProcessStartTrace / StopTrace log
  16:04:25.029 START procexp64.exe pid=2468 ppid=3644 parent=powershell
  16:04:25.732 STOP  procexp64.exe pid=2468
```

Seven tenths of a second from start to kill. The 32-bit `procexp.exe` is not named in the filter, which is the hint behind a later question.

The other binding is the nastier one. `TimingIntervalTrigger` fires on a timer and runs a second VBScript consumer, so the name of the other script is **LaunchBeaconingBackdoor**. It reads the machine GUID, calls out to a lookalike Google domain, and depending on a response header either executes VBScript, stores a payload in the WMI repository, deletes one, or spawns a hidden process. Buried in it is a borrowed Base64 decoder with its author credit intact:

```
  ' Decodes a base-64 encoded string (BSTR type).
  ' 1999 - 2004 Antonin Foller, http://www.motobit.com
  '1999 Antonin Foller, Motobit Software, http://Motobit.cz
```

The software company in the script is **Motobit Software** and its two websites are **http://www.motobit.com, http://Motobit.cz**. The room then asks you to search for the script name plus one of those sites to identify the attack tool. The intended route is a web search, which lands on Matt Graeber's proof of concept, **WMIBackdoor.ps1**. I confirmed it from the box instead, because the attacker left a copy on disk:

```
  # Select-String counts against C:\TMP\WMIBackdoor.ps1
  LaunchBeaconingBackdoor: 1
  motobit: 2
  KillProcess: 4
  TimingIntervalTrigger: 1
```

So the file's location on the local machine is **C:\TMP**, which turns out to be the attacker's whole staging directory: Mimikatz, a netcat port in PowerShell, nbtscan, a PsExec clone, and a 40 MB memory dump.

{{< ad >}}

## Task 1: Catching the processes that flash and vanish

Sit on the desktop for a few minutes and a blank PowerShell window pops up and disappears. The scheduled task triggers explain it: `falshupdate22` repeats every two minutes and `GameOver` every five. A WMI process trace confirms both and gives the parent for free.

```
  # Win32_ProcessStartTrace / StopTrace log
  15:47:01.933 START mim.exe pid=4692 ppid=920 parent=svchost
  15:47:05.964 START powershell.exe pid=1108 ppid=920 parent=svchost
  15:47:10.000 STOP  powershell.exe pid=1108
  15:48:20.397 STOP  mim.exe pid=4692

  # services hosted in PID 920 include: Schedule
```

The two processes are **mim.exe, powershell.exe** and their parent is **svchost.exe**, specifically the instance hosting the Task Scheduler service. The question's hint says to figure out how to launch Process Explorer for this, and renaming the binary or using the 32-bit build would do it, but the trace answers the question without fighting the WMI trap. One caveat on the wording: PowerShell really is gone in about four seconds, while `mim.exe` stayed up for 80 seconds on my instance.

For the next two questions the room wants Procmon. I captured to a backing file across one five-minute cycle, then opened the capture and filtered on `Process Name is mim.exe`.

![Procmon filtered to mim.exe with Process Start as the first operation](/img/thm-investigatingwindows2/04-procmon-process-start.png)

The first operation is **Process Start**. Opening that event's properties shows what Procmon records for it.

![Procmon Event Properties for the Process Start event showing Parent PID, Command line, Current directory and Environment](/img/thm-investigatingwindows2/05-procmon-event-properties.png)

The four pieces of information on the Event tab are **Parent PID, Command line, Current directory, Environment**. Parent PID 920 matches the trace, and the command line is the Mimikatz one from the task.

Two things went wrong in this stage and both are worth knowing about.

First, the pop-up window kept stealing focus mid-click, so I disabled the two tasks while I worked in the Procmon GUI. A few minutes later Windows Defender quarantined `GameOver` as `HackTool:Win32/Mimikatz.I` and removed it. I cannot prove the disable caused that, but the task had survived every earlier run and the likely trigger is the rewritten task file getting scanned. That is why it is missing from the first screenshot. On a lab box it is a shrug. On a real case it is evidence altered by the investigator.

Second, the question about disk operations points at Process Hacker's Disk tab. Process Hacker 2.39 crashed on launch on my instance, three times, with and without saved settings:

![Process Hacker has stopped working crash dialog on the lab server](/img/thm-investigatingwindows2/08-process-hacker-crash.png)

```
  # Application log, event 1000
  Faulting application name: ProcessHacker.exe, version: 2.39.0.124
  Faulting module name: ntdll.dll, version: 10.0.14393.2608
  Exception code: 0xc0000005
```

The Disk tab labels I/O that it cannot attribute to a live process as **No Process**, which fits the answer mask and was accepted. I want to be plain that this is the one answer in the room I could not confirm on screen.

## Task 1: Reading the Loki scan

Loki is in the Tools folder. Log to a file so you can search it afterwards:

```
  # from Tools\loki_0.33.0\loki
  loki.exe -l C:\Users\Administrator\Desktop\loki-live.log
```

A note on timing. A previous full scan log on the box ran for one hour and 47 minutes, and the `ntds.dit` warnings the room tells you to wait for showed up 35 minutes in. Every question is answered by the time Loki finishes `C:\Users\Public`, about nine minutes after start, so I stopped it there.

The log opens with initialisation, then the WMI scan:

```
  # module order in the log
  Init > PESieve > Init > WMIScan > Init > ProcessScan > FileScan

  # the four WMIScan warnings, trimmed
  CLASS: __eventFilter NAME: TimingIntervalTrigger
  CLASS: __eventFilter NAME: ProcessStartTrigger
  CLASS: __FilterToConsumerBinding CONSUMER: ...LaunchBeaconingBackdoor
  CLASS: __FilterToConsumerBinding CONSUMER: ...KillProcess
```

The module after Init is **WMIScan**. Strictly, a single PESieve line appears between the Init lines first and it is also seven letters, so the mask does not settle it, but WMIScan is the one the grader wants. The eventFilter in the second warning is **ProcessStartTrigger** and the class name in the fourth is **__FilterToConsumerBinding**. Loki found the same subscription I had pulled apart by hand, which is a good sanity check in both directions.

The file scan starts with two JSP web shells in the IIS web root, which no question asks about but which are a likely entry point.

![Loki console showing alerts for b.jsp and tests.jsp web shells in C:\inetpub\wwwroot](/img/thm-investigatingwindows2/06-loki-webshell-alerts.png)

Then it reaches the staging directory:

```
  # C:\TMP hits, trimmed
  Warning  80 C:\TMP\mim-out.txt            Mimikatz_Logfile
  Alert   160 C:\TMP\nbtscan.exe            FIRST_BYTES: 4d5a90000300000004000000ffff0000b8000000
              REASON_1: File Name IOC matched  DESC: Known Bad / Dual use classics
  Alert   105 C:\TMP\p.exe                  REASON_2: Yara Rule MATCH: APT_Cloaked_PsExec
              MATCHES: Str1: psexesvc.exe Str2: Sysinternals PsExec
  Warning  60 C:\TMP\schtasks-backdoor.ps1  PowerShell_Susp_Parameter_Combo
  Info        Scanning memory dump file somethingwindows.dmp
  Warning  60 C:\TMP\xCmd.exe               XOR_4byte_Key
              DESCRIPTION: Detects an executable encrypted with a 4 byte XOR (also used for Derusbi Trojan)
```

The binary alert with those first bytes is **nbtscan.exe** and its reason 1 description is **Known Bad / Dual use classics**. Three executables in that folder share the same MZ header bytes, so the question only narrows to one because `nbtscan.exe` is the first alert listed. The binary marked APT Cloaked is **p.exe**, with matches **psexesvc.exe, Sysinternals PsExec**: a PsExec with the name filed off, the same one in the Run key. The alert associated with `somethingwindows.dmp` is **schtasks-backdoor.ps1**, and the link is nothing deeper than log position, since the dump scan line sits directly under it. The encrypted binary similar to a trojan is **xCmd.exe**.

The last cluster is in the Public profile.

![Loki console showing the CACTUSTORCH hit on en-US.js and alerts for procdump64.exe and svchost.exe in C:\Users\Public](/img/thm-investigatingwindows2/07-loki-users-public-alerts.png)

The binary masquerading as a core Windows process is **C:\Users\Public\svchost.exe**. The legitimate one lives in **C:\Windows\System32**, and at 8,192 bytes the fake also trips a rule for an implausible svchost size. Its reason 1 description is **Stuff running where it normally shouldn't**. The hacktool in the same folder is **en-US.js**, and the YARA rule match is **CACTUSTORCH**, a shellcode launcher that hides in a JScript file with a locale-looking name.

## Task 1: Finishing the YARA rule for the file Loki missed

Compare the Loki hits against the directory listing and one obvious file is absent. Loki flagged the Mimikatz output file but not the Mimikatz binary, so the binary that did not show in the results is **mim.exe**.

The Tools folder has a half-written rule for it:

```
rule mimikatz
{
	strings:
		$s1 = "??.??1"
		$s2 = "??.?x?"
		$s3 = "v?.?.????7"
	condition:
		all of them
}
```

Run as shipped it only fires its second rule, on the LSASS dump. To fill the blanks, pull strings from the binary and filter by the shapes the placeholders describe.

```
  # strings64.exe C:\TMP\mim.exe, filtered by pattern
  2x v2.0.50727
  3x mk.ps1
  3x mk.exe

  # version resource
  OriginalFilename : mk.exe
```

The three strings are **mk.ps1, mk.exe, v2.0.50727**. I saved a completed copy of the rule and ran both versions.

![yara64 output: the stub only matches the memory dump, the completed rule matches mim.exe on all three strings](/img/thm-investigatingwindows2/09-yara-rule-match.png)

The version string is the .NET 2.0 CLR marker, which tells you this is not stock Mimikatz but a .NET wrapper around it. That also explains why a signature set tuned to the native binary walked straight past.

## Takeaways

**Enumerate WMI subscriptions before you trust your tools.** The attacker did not hide from Process Explorer, they made the box kill it. If an analysis tool misbehaves on a suspect host, treat that as a finding and query `__EventFilter`, `__EventConsumer` and `__FilterToConsumerBinding` in `root\subscription` before anything else. It takes three commands and it would have explained the first eight questions of this room on its own.

**Your investigation changes the host, so capture first and touch second.** Shortly after I disabled one scheduled task, Defender deleted it. Record the task definitions, registry values and file hashes before you disable, rename or open anything, and prefer read-only queries over clicks. The same habit covers scanner gaps: Loki is a fast first pass, not a verdict, and the one tool it missed here was the most damaging file in the folder.

Room solved 100%: 1 task, 30 answers.
