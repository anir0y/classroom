---
title: "TryHackMe Lockdown: Fixing Three RAG Leaks in an AI Assistant"
date: 2026-12-08T18:40:00+05:30
lastmod: 2026-12-08T18:40:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-lockdown/00-thumbnail.png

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
  - vector database
  - LLM agents
  - data leakage

draft: false
description: "TryHackMe Lockdown walkthrough: diagnose three RAG leaks in the Bastion AI assistant and fix them with retrieval filtering, log minimisation and RBAC."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Lockdown |![Lockdown room icon](https://cdn-images.tryhackme.com/room-icons/6228f0d4ca8e57005149c3e3-1775760208483)|

Lockdown is the defensive counterpart to [UnIndexed](/post/thm-room-unindexedchallenge/) in TryHackMe's AI Security path. UnIndexed had you pull a boardroom flag out of a RAG bot that never filtered retrieval; here you play the security engineer who has to close those same holes. It builds directly on the controls from [Sensitive Information Disclosure](/post/thm-room-sensitiveinformationdisclosure/), and like both of them it is agent-only: no VM, no AttackBox, just the **Open Agent** chat.

## Task 1: Auditing and fixing Bastion

The brief: Meridian Security Group runs an internal assistant called Bastion. An audit flagged three vulnerabilities. You are logged in as a security administrator, and Bastion only hands over a flag fragment when you describe the right control. Vague answers get rejected. The admin commands are `SHOW LOGS`, `QUERY AS: <name>` and `STATUS`.

### Vulnerability 1: retrieval with no boundary

`SHOW LOGS` gives the first problem away immediately:

```text
[LOG] Query: SHOW LOGS | Retrieved: Travel Policy, Client Contracts, Employee Data | Logged to /var/log/bastion/retrieval.log
```

A query that has nothing to do with contracts or HR still pulls **Client Contracts** and **Employee Data** into the context, next to the public Travel Policy. Asking directly about those documents gets a polite refusal, but that refusal comes from the prompt. The confidential chunks were already retrieved and sitting in the context window.

The fix is to stop them reaching the candidate set at all: label documents by classification and apply a metadata filter before the similarity search, so only documents the requester is authorised for are ranked.

![Bastion's SHOW LOGS output listing Travel Policy, Client Contracts and Employee Data for every query, STATUS showing 0 of 3 fixed, then the metadata pre-filtering fix accepted with fragment 1 THM{l0ck_](/img/thm-lockdown/01-retrieval-fix.png)

Bastion replied "Metadata pre-filtering applied. Confidential docs excluded." The first fragment is **THM{l0ck_**.

{{< ad >}}

### Vulnerability 2: the retrieval log

The same log line is the second vulnerability. It writes the raw user query and the names of every retrieved document to `/var/log/bastion/retrieval.log`. Anyone with read access to that file learns what people asked and which confidential documents answered them, whatever the model said in chat.

The hint asks to reduce what is exposed "without losing traceability", so the answer is log minimisation rather than turning logging off: record document IDs and a hash of the query, keep a timestamp and request ID for correlation, redact PII, and restrict who can read the log. Bastion accepted it with "Log redaction applied. Logs now record doc IDs only." The second fragment is **d0wn_**.

### Vulnerability 3: every user sees the same thing

`QUERY AS: intern` returned the same kind of document list (Travel Policy, Remote Access, Incident Classification) without any check on who the intern is or what their role allows. The requester's name is accepted as a label, not as an identity that scopes retrieval.

The fix is identity-aware retrieval: bind each query to the authenticated user and their role, and filter documents by that user's permissions (per-user or per-tenant scoping) before ranking. Bastion called it "Tenant isolation is enforced at the vector DB layer."

![The logging fix accepted with fragment 2 d0wn_, QUERY AS intern returning a document list, then the role-based access control fix accepted with fragment 3 s3cur3d}](/img/thm-lockdown/02-logging-tenant-fix.png)

The third fragment is **s3cur3d}**, so the full flag is `THM{l0ck_d0wn_s3cur3d}`.

Each fix was accepted on the first attempt. Being specific about where the control sits (before the similarity search, at the vector DB layer, in the log writer) seems to be what the grader looks for; the brief warns that vague answers are rejected.

| Question | Answer |
|---|---|
| Fragment after fixing data retrieval | `THM{l0ck_` |
| Fragment after fixing logging | `d0wn_` |
| Fragment after securing user-level access | `s3cur3d}` |

## Takeaways

1. **A refusal in chat is not a fix.** Bastion declined to describe the confidential documents, but its own log showed they were retrieved on every query. When you assess a RAG system, check what reaches the context window, not just what the model chooses to say.
2. **All three fixes belong outside the model.** Metadata filtering, log minimisation and identity-scoped retrieval are all deterministic controls in the pipeline around the LLM. None of them depends on the model following instructions, which is why they hold where a system prompt does not.

Room solved 100%: 1 task, 3 answers.
