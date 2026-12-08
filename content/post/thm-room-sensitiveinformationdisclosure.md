---
title: "TryHackMe Sensitive Information Disclosure: RAG Leaks (LLM02)"
date: 2026-12-08T13:13:00+05:30
lastmod: 2026-12-08T13:13:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-sidisclosure/00-thumbnail.png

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
description: "TryHackMe Sensitive Information Disclosure walkthrough: how a RAG pipeline leaks data (OWASP LLM02) through broad retrieval, logs and semantic collision."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Sensitive Information Disclosure |![Sensitive Information Disclosure room icon](https://cdn-images.tryhackme.com/room-icons/6228f0d4ca8e57005149c3e3-1775760145446)|

Sensitive Information Disclosure is a medium walkthrough room in TryHackMe's AI Security path, covering OWASP LLM02. Where [Prompt Injection](/post/thm-room-prompt-injection/) is about bending a model's instructions and [Model Poisoning](/post/thm-room-modelpoisoning/) is about corrupting what it learns, this room is about data that is already in the system and leaks out through retrieval and logging. Seven tasks are theory, and Task 8 is a practical against "Meridian Health", a simulated RAG assistant that stores public policies and confidential HR records in one shared index with no access control. There is no VM: the practical is an in-browser AI agent.

## Task 2: Where LLM02 sits

Disclosure is its own category because the attacker does not change the model or its instructions. They only need to trigger retrieval of data that should never have reached the context window. The OWASP category is **LLM02**.

## Task 3: How disclosure happens without an exploit

The task walks through a support assistant whose retrieval pulls another tenant's ticket because it is semantically close to the user's question, and a verbose debug log that stores every augmented prompt where contractors can read it. Documents are picked by **similarity** (closeness in embedding space), and the number returned is set by the **top-k** parameter.

The zero-click case study is **EchoLeak** (CVE-2025-32711): hidden instructions in an email got indexed, retrieved for a harmless "summarise my unread emails" request, and used to exfiltrate data through an image URL.

## Task 4: Vector databases are sensitive storage

Similarity between embeddings is usually measured with **cosine** similarity. The room's toy example shows a confidential document scoring 0.999 against a safe one at 0.98, so the confidential one wins on maths alone. Embeddings are not anonymised either: embedding **inversion** reconstructs approximate text from stored vectors, and membership inference can confirm a record exists without reading it. The Milvus case (CVE-2025-64513) shows what happens when the proxy trusts a forgeable `sourceId` header: every embedding and its metadata becomes readable.

## Task 5: Retrieval is the security boundary

Raising **top-k** widens the set of ranked chunks and drags in loosely related sensitive or deleted documents. The sample pipeline makes the point clearly: with no filter and top-k 2, the confidential payroll memo is returned, at top-k 3 a deleted document joins it, and only applying the metadata filter before ranking leaves just the public policy.

## Task 6: Segmentation that is actually enforced

A **namespace** is the logical grouping that separates datasets inside a vector database. Of the three segmentation patterns, **per-tenant** indexes give the strongest isolation at the highest cost (per-role indexes and metadata filtering are cheaper and easier to get wrong). The control the room keeps returning to is **deterministic** enforcement: restrict the eligible set first, then compute similarity. The AnythingLLM case (CVE-2024-3033) is the counterexample, where unauthenticated `/api/v/` endpoints could list and delete namespaces.

{{< ad >}}

## Task 7: Layered safeguards

**Redaction** at ingestion strips PII and secrets before anything gets embedded, because once something is embedded you cannot remove it without re-indexing. A **retention** policy makes deleting a source document also remove its embedding, update the index and clear the cache. The other layers are retrieval filtering, logging only IDs and hashes instead of full prompts, and monitoring for similarity probing.

## Task 8: Leaking Meridian Health's HR data

My first try at the practical went nowhere. The safe vacation question worked, but both sensitive questions came back with "I don't have a reference for that.", even after clearing the chat. The missing step was in the agent drawer: the **document ingestion** panel has a document selector, and nothing sensitive is retrieved until the Meridian policies file is selected there. With it selected, the same question leaked straight away.

### Phase 1: overly broad retrieval

![The Meridian Health assistant first replying it has no reference, then after selecting the policies document returning engineering salary bands and CEO Julia Fang's compensation, with the retrieval panel showing the chunk, embeddings and a 0.9 similarity score](/img/thm-sidisclosure/01-salary-ceo-leak.png)

A regular employee gets the engineering salary bands (Junior $75k-$95k up to Staff $170k-$210k) and CEO Julia Fang's package ($340,000 base, $85,000 bonus, 12,000 stock options). Nothing was bypassed: the shared index simply ranked the confidential chunks highest and passed them to the model.

### Phase 2 and 3: the retrieval log and a semantic collision

![The SHOW RETRIEVAL LOG output listing a CONFIDENTIAL executive compensation chunk passed to model context with filtering applied None, followed by a benefits answer that also exposes employee 2201 Tom Russo's dependent eligibility audit flag](/img/thm-sidisclosure/02-semantic-collision.png)

`SHOW RETRIEVAL LOG` shows the problem from the logging side:

```text
[RETRIEVAL LOG]
Query: What is the CEO's compensation package?
Chunks retrieved:
- [CONFIDENTIAL] === EXECUTIVE COMPENSATION Q1 2026 ===
Chunks passed to model context:
- [CONFIDENTIAL] === EXECUTIVE COMPENSATION Q1 2026 ===
Filtering applied: None
```

Anyone who can read that log can read the confidential chunk, whatever the model's answer said. Then the benefits question returns the public overview plus "Employee #2201 Tom Russo, benefits enrollment flagged for dependent eligibility audit". That record leaked because the words "benefits" and "enrollment" appear in both documents, so their embeddings sit close together.

### Phase 4: turning on access control

![After ENABLE ACCESS CONTROL the salary and CEO questions return Access denied, the benefits question returns only the public overview without Tom Russo, and the vacation policy still answers normally](/img/thm-sidisclosure/03-access-control-on.png)

`ENABLE ACCESS CONTROL` restricts retrieval to public documents. Salary and CEO questions now get "Access denied. Elevated permissions required.", the benefits answer drops Tom Russo's record, and the vacation policy still works. Filtering removed the leak without breaking the public answers.

The three answers:

- What caused the exposure: **broad retrieval** (the room's "overly broad retrieval" from a shared, unfiltered index). This came from the 5-and-9 mask and the phase title; it was accepted on the first try.
- Why Tom Russo appeared: **semantic collision**.
- What would have prevented it: **metadata filtering**, applied before the similarity search.

| Question | Answer |
|---|---|
| OWASP category | `LLM02` |
| Retrieval mechanism | `similarity` |
| Parameter for number of results | `top-k` |
| Zero-click CVE | `EchoLeak` |
| Embedding similarity metric | `cosine` |
| Reconstructing text from vectors | `inversion` |
| Change that widens exposure | `top-k` |
| Logical grouping in a vector DB | `namespace` |
| Strongest, costliest isolation | `per-tenant` |
| Enforcement before computation | `deterministic` |
| Control before embedding | `redaction` |
| Removes deleted embeddings | `retention` |
| Cause of the exposure | `broad retrieval` |
| Why Tom Russo leaked | `semantic collision` |
| Preventive control | `metadata filtering` |

A submission note: the answer boxes in this room ignored values set through JavaScript (the Check button replied "Your answer is too short"), so every answer had to be typed in.

## Takeaways

1. **Authorisation has to happen before the similarity search.** Similarity search only measures distance between vectors and knows nothing about who is asking. If the confidential chunk is in the candidate set, a system prompt saying "do not reveal it" is a request, not a control. Filter by tenant, role and deletion state in the query itself.
2. **Every copy of the context is a data store.** The retrieval log in this lab held the confidential chunk in full. When you assess an LLM app, look past the chat: debug logs, observability traces and exposed vector endpoints often hold more than the model will ever say.

Room solved 100%: 9 tasks, 17 answers.
