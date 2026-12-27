---
title: "TryHackMe Mt. Ransummit: Shamir Secret Sharing Unlock"
date: 2026-12-27T10:34:00+05:30
lastmod: 2026-12-27T10:34:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-ransummit/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - Side Quest
  - cryptography
  - shamir secret sharing
  - pbkdf2
  - aes-gcm
  - client-side security
  - reverse engineering

draft: false
description: "The Mt. Ransummit unlock is a 6-of-9 Shamir secret sharing gate. Rebuild the ticket from the sidequest flags and see why its required slot is only cosmetic."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|

Mt. Ransummit is the finale gate for the 2026 Side Quest, the bonus track that runs alongside Advent of Cyber. It is not a VM. It is a single static page that asks for the final flags from the nine sidequests: [The Unwinnable Game](/post/thm-room-sq1-unwinnable-game/), [Box Office](/post/thm-room-sq2-box-office-4npjbgdt/), [Doctors Orders](/post/thm-room-sq3-doctors-orders/), [Hand-Me-Down](/post/thm-room-sq4-hand-me-down/), [Silent Night](/post/thm-room-sq5-silent-night/), [The Matryoshka](/post/thm-room-sq6-the-matryoshka/), [Peak 404](/post/thm-room-sq7-peak404/), and [The Stream](/post/thm-room-sq8-the-stream/). Enter enough of them and it hands back a ticket to the finale room.

The interesting part is what "enough" means. The page says any 6 of 9 flags unlock the room, "as long as one of them is Sidequest 9". That second clause is a lie the browser tells you. This writeup pulls the page apart, shows the real cryptography, and reconstructs the ticket from six flags without Sidequest 9.

Because this is a static site, there is no VM, no AttackBox, and no network target. Everything happens in the page bundle, which anyone can fetch and read.

## The unlock page

The page is one self-contained HTML file with the whole app inlined. Fetch it and the configuration object falls straight out:

```javascript
  // config embedded in the page bundle
  const config = {
    version: 1,
    title: "Unlock your ticket to scaling Mt. Ransummit",
    kdf: { alg: "PBKDF2-SHA256", iterations: 200000 },
    threshold: 6,
    total: 9,
    slots: [
      { id: 1, label: "Sidequest 1", required: false,
        salt: "jRFlH0j6HCnE+x8XbsPCVg==", nonce: "HR+Iz7DJtp0QNSCJ", ct: "..." },
      // slots 2 through 8, same shape
      { id: 9, label: "Sidequest 9", required: true,
        salt: "Td+dsDju0pNSx38aEDZ1mg==", nonce: "qvBzpEWkNiDz/1qR", ct: "..." }
    ],
    final: { hkdfSalt: "TwMkJF+dqe5V3CFVtSo2LQ==", nonce: "4GDGCMzfITftCftC", ct: "..." }
  };
```

Nine slots, one per sidequest. A threshold of 6. A `final` block that holds the real secret. The footer credits the scheme honestly: "Powered by Shamir's Secret Sharing".

## How one slot is built

Each slot carries a 16-byte `salt`, a 12-byte `nonce`, and a base64 ciphertext. The page never stores a flag or a hash of a flag. Instead it uses the flag as key material, so a slot only decrypts if you supply the exact flag it was built with. Reading the deobfuscated verify routine:

```javascript
  // verify one slot against an entered flag
  async function verifySlot(config, slot, flag) {
    const salt  = b64(slot.salt);
    const nonce = b64(slot.nonce);
    const ct    = b64(slot.ct);
    const key   = await pbkdf2(flag.normalize("NFC").trim(), salt, config.kdf.iterations); // 32 bytes
    const aad   = utf8("thm-slot-v1:" + slot.id);          // associated data per slot id
    const pt    = aesGcmDecrypt(key, nonce, aad, ct);       // throws if the tag is wrong
    return JSON.parse(pt);                                  // { x, y, r }
  }
```

So the primitives are:

- Key: `PBKDF2-HMAC-SHA256(flag, salt, 200000)`, 32 bytes.
- Cipher: AES-256-GCM, with the slot id bound in as additional authenticated data (`thm-slot-v1:1`, `thm-slot-v1:2`, and so on).
- Plaintext: a small JSON object `{ x, y, r }`, which is a point on the Shamir polynomial. `x` is the slot id, `y` is a base64 32-byte share, and `r` is an optional extra value.

The flag is normalized with `NFC` and trimmed, nothing more. No lowercasing, no stripping of the `THM{...}` wrapper. The flag goes in exactly as the room issued it.

## Deriving a share from a flag

I collected the final flags from all nine sidequests and replayed the exact scheme offline. One of them is not a `THM{...}` string at all: Box Office ends in a Sokoban board, and the accepted answer is the plain board code `BCA-BGHCD`, so that is what slot 2 expects. Sidequest 9 ends in a CAN diagnostic module pivot onto a gateway, and its final flag keys slot 9. The cryptography is standard, so the Python `cryptography` package reproduces it directly:

```python
  from cryptography.hazmat.primitives.ciphers.aead import AESGCM
  from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
  from cryptography.hazmat.primitives import hashes
  import base64, json

  def slot_key(flag, salt):
      kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=200000)
      return kdf.derive(flag.encode())

  def open_slot(slot_id, salt_b64, nonce_b64, ct_b64, flag):
      key   = slot_key(flag, base64.b64decode(salt_b64))
      nonce = base64.b64decode(nonce_b64)
      ct    = base64.b64decode(ct_b64)
      aad   = ("thm-slot-v1:%d" % slot_id).encode()
      pt    = AESGCM(key).decrypt(nonce, ct, aad)   # AES-GCM verifies the tag here
      return json.loads(pt)                          # { "x": 1, "y": "...", "r": null }
```

A wrong flag fails the GCM tag check and raises. A correct flag returns a clean point. Running every flag against every slot verified all nine, which is three over the threshold of six. The page agrees: entering the nine flags turns every card green and lights the Unlock button.

{{< ad >}}

## Reconstructing the secret

Shamir Secret Sharing splits a secret into `n` shares so that any `t` of them rebuild it and fewer learn nothing. Here `t` is 6 and `n` is 9. The shares are points over GF(256), the same 256-element field AES uses, with reducing polynomial `0x11b`. The secret is recovered by Lagrange interpolation evaluated at `x = 0`:

```python
  def combine(points):                 # points: list of (x, 32-byte share)
      length = len(points[0][1])
      secret = bytearray(length)
      for i in range(length):
          acc = 0
          for j, (xj, yj) in enumerate(points):
              num = den = 1
              for m, (xm, _) in enumerate(points):
                  if m == j:
                      continue
                  num = gmul(num, xm)      # (0 xor xm) == xm in this field
                  den = gmul(den, xj ^ xm)
              acc ^= gmul(yj[i], gmul(num, ginv(den)))
          secret[i] = acc
      return bytes(secret)
```

Feed it any six of the seven recovered points and it returns a 32-byte secret. The point set does not matter, which is the whole promise of the scheme: any six valid shares give the same answer.

## The final ticket

The `final` block is sealed under a key derived from that reconstructed secret. The page runs the secret (plus the `r` values of any required slots, more on that below) through HKDF-SHA256, then AES-GCM decrypts the ticket:

```python
  from cryptography.hazmat.primitives.kdf.hkdf import HKDF

  required_r = b"".join(base64.b64decode(p["r"]) for p in shares if p["r"])  # empty here
  ikm = secret + required_r
  key = HKDF(algorithm=hashes.SHA256(), length=32,
             salt=hkdf_salt, info=b"thm-room-url-v1").derive(ikm)
  ticket = AESGCM(key).decrypt(final_nonce, final_ct, b"thm-room-url-v1")
```

The GCM tag verified and the plaintext was a clean TryHackMe room invite link to the finale, `https://tryhackme.com/jr/sq10-...` (redacted here, since it gates a room others are meant to earn). A verifying tag is proof the reconstruction is correct: AES-GCM does not return plaintext for a wrong key. Clicking Unlock room on the real page revealed the same link, which is the expected result once all nine flags are in.

![Nine of nine sidequest flags verified on the Mt. Ransummit unlock page, the Sidequest 9 requirement satisfied, and the Unlock room button lit green](/img/thm-ransummit/01-verified.jpg)

## The finding: the required slot is cosmetic

I entered all nine flags and unlocked the page the intended way, but the scheme never actually needed Sidequest 9. Look again at that HKDF input. The required slots contribute their `r` values to the key, which would make Sidequest 9 genuinely mandatory. Except every slot in this build ships `r: null`. The `required_r` string is empty, so the final key is derived from the reconstructed secret alone. Any six of the nine flags decrypt the ticket, Sidequest 9 included or not.

The "one of them must be Sidequest 9" rule lives only in the view layer. The Unlock button is disabled until a boolean flips, and that boolean is set in the browser:

```javascript
  const canUnlock = verifiedCount >= config.threshold && slot9Verified;  // UI gate only
```

Nothing in the cryptography enforces it. The page could have bound Sidequest 9 into the final key by putting a non-null `r` on that slot and mixing it into HKDF, which is exactly the hook the code leaves open. It just never did. So the control that looks like the hard requirement is a client-side check, and the client is the attacker's to edit.

This is the same lesson that shows up in web applications constantly: a gate rendered and evaluated on the client is a suggestion, not a boundary. A greyed-out button, a hidden field, a disabled form, a "you must do X first" banner. If the server (or here, the cryptography) does not independently enforce it, the check is decoration. The honest fix is cheap and the code was one `r` value away from it.

## Takeaways

- Shamir Secret Sharing with threshold `t` means any `t` shares reconstruct the secret, full stop. If a design wants a specific share to be mandatory, that share has to be mixed into the final key derivation, not just checked in the interface. A verifying AEAD tag is your proof that a reconstruction is correct, so you never have to guess whether you got it right.
- A requirement enforced only in client-side code is not a requirement. The browser renders the gate and the browser evaluates it, so the attacker owns both. Push every security-relevant check to the side you actually control, and treat a disabled button or a hidden field as a hint about intent, never as a boundary.

Unlock solved: all 9 sidequest flags verified and the finale ticket recovered, with the required slot shown to be enforced only in the browser.
