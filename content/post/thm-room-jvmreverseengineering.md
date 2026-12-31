---
title: "TryHackMe JVM Reverse Engineering: Bytecode and String Deobfuscation"
date: 2027-01-01T01:09:00+05:30
lastmod: 2027-01-01T01:09:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-jvm/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - reverse engineering
  - JVM
  - Java
  - bytecode
  - javap
  - deobfuscation
  - crackme
  - malware analysis
  - static analysis

draft: false
description: "Solve the TryHackMe JVM Reverse Engineering room: read Java bytecode with javap, reverse four crackmes, and beat a stack-trace-keyed string deobfuscation routine."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|JVM Reverse Engineering |![JVM Reverse Engineering room icon](https://cdn-images.tryhackme.com/room-icons/0f8c6039ad037f3a19a394be967b81f6.png)|

JVM Reverse Engineering is a medium reverse engineering room that walks a compiled Java program back to the behaviour its author tried to hide. It climbs from printing Hello World to a final jar the author claims no decompiler can read, and the only tools you truly need are the JDK and a bit of patience. If you came from the .NET side of this skill, like [The Interview](/post/thm-room-theinterview/) where a quarantined payload is recovered and reversed in dnSpy, or from [Basic Malware RE](/post/thm-room-basicmalwarere/), this room is the Java equivalent: javap for disassembly, a decompiler when one works, and hand written bytecode analysis when it does not.

Everything below was done offline. Each task ships a `.class` file or a jar you download, so there is no VM, no AttackBox, and no target IP. I used OpenJDK 17 (`javap` and `java`) and a few short reflection harnesses.

## Task 1: the JVM is a stack machine

Java source compiles to bytecode for a stack based virtual machine. Instead of registers, operands live on an operand stack: you push values, and instructions consume the top of the stack. The first task is pure comprehension once you accept that model.

The first question hands you a sequence and asks what sits on top of the stack:

```text
  LDC 0     push 0           -> [0]
  LDC 3     push 3           -> [0, 3]
  SWAP      swap top two     -> [3, 0]
  POP       drop the top     -> [3]
  INEG      negate the top   -> [-3]
```

The answer is **-3**. The second question asks which opcode gives the XOR of two longs. Java has typed arithmetic opcodes, so the long variant of XOR is **lxor** (the int variant is `ixor`, which shows up later). The third question asks what the `-v` flag on javap stands for, which is **verbose**.

## Task 2: javap tells you everything

`javap` is the disassembler bundled with every JDK. With `-v -p` it prints the constant pool, the superclass, the source file name, and every method, private members included.

```
javap -v -p Main.class
```

Three facts fall straight out of the header and the `main` method:

```
  Compiled from "SecretSourceFile.java"
  class Main
  super_class: #6    // java/lang/Object

  public static void main(java.lang.String[]);
         0: iconst_0
         1: istore_1
         2: getstatic  java/lang/System.out
         5: ldc        "Hello World"
         7: invokevirtual println
        10: iinc       1, 2
        13: return
```

The source file is **SecretSourceFile.java**, and the superclass in internal name format is **java/lang/Object**. For the last question, trace local variable slot 1: `iconst_0; istore_1` stores 0 into slot 1, then `iinc 1, 2` adds 2 to it, so by the time `return` runs, slot 1 holds **2**.

## Task 3: a password sitting in the constant pool

The third task is a password checker. Disassembling `main` shows the whole logic is one `String.equals`, and the constant pool holds the compared value in cleartext.

```
  10: aload_1
  11: ldc           #2     // String yxvF2ho95ANJVCX
  13: invokevirtual        // Method java/lang/String.equals
  16: ifeq          28     // wrong password branch
```

Every UTF-8 literal in a class file lives in the constant pool, and `javap -v` prints it, so the password **yxvF2ho95ANJVCX** is readable without running anything. Passing it to the program confirms the check.

![javap -v dumps the constant pool, exposing the plaintext Task 3 password](/img/thm-jvm/01-task3-password.png)

## Task 4: XOR string obfuscation

Task 4 moves the secret out of the constant pool. Now `main` compares your input to the return value of a private `xor` method applied to a stored string `aRa2lPT6A6gIqm4RE`. Reading the bytecode of `xor` shows a tiny transform: for each character index `i`, it computes `in[i] XOR (i % 3)`.

```
  24: caload               load in[i]
  27: iload_3              push i
  28: iconst_3
  29: irem                 i % 3
  30: ixor                 in[i] ^ (i % 3)
  31: i2c
  32: castore              out[i] = result
```

That is a one line decode, no decompiler required. The result is **aSc2mRT7C6fKql6RD**, and the real jar prints `Correct!` for it.

![The xor method is out[i] = in[i] XOR (i % 3), reimplemented in one line of Python](/img/thm-jvm/02-task4-xor.png)

{{< ad >}}

## Tasks 5 and 6: an anti reflection decoder

Task 5 is a read only primer on ASM and the Java Deobfuscator project, which use bytecode rewriting to strip obfuscation. Task 6 is where it earns its "Advanced String Obfuscation" title. The jar unpacks to three classes named `0`, `1`, and `c`. The string decoder `1.a(int, int)` is control flow flattened into a state machine driven by a `lookupswitch`, and the per character XOR key is not constant. It cycles through five cases:

```text
  idx % 5 == 0: ch ^ 2
  idx % 5 == 1: ch ^ j                      (the second argument)
  idx % 5 == 2: ch ^ classNameHash
  idx % 5 == 3: ch ^ methodNameHash
  idx % 5 == 4: ch ^ (classNameHash + methodNameHash)
```

The trap is in `classNameHash` and `methodNameHash`. The decoder calls `Thread.currentThread().getStackTrace()`, reads frame index 2 (its own caller), and folds `getClassName().hashCode()` and `getMethodName().hashCode()` into the key. When `main` calls the decoder, that caller frame is `0.main`, so the key is correct. Call it from a reflection harness and the caller frame is your harness, the hashes differ, and you get garbage. This is the anti virtualisation the task warns about.

The fix is not to fight the obfuscation but to reproduce the expected frame. The real caller is class `0` method `main`, so `classNameHash` is `"0".hashCode()` (48) and `methodNameHash` is `"main".hashCode()` (3343801). Reimplementing the decoder with those two constants, then validating against the program's own known strings (the `Correct!`, `Incorrect`, and `Please provide a password` messages it decodes), proves the reimplementation is right before I trust the recovered secret.

```
  classHash("0")=48  methodHash("main")=3343801
  a(2,2)   = Correct!
  a(3,38)  = Incorrect
  a(4,87)  = Please provide a password
  PASSWORD = YafLa7T4m06e1c5R73wkEo4692G
```

The password is the string `main` actually compares against, `c(a(1,95))`: **YafLa7T4m06e1c5R73wkEo4692G**. The real jar agrees.

![Reconstructing the stack-trace-keyed decoder with the real caller hashes recovers the Task 6 password](/img/thm-jvm/03-task6-stacktrace.png)

## Task 7: Extreme Obf

The final jar piles on anti analysis. The archive itself carries corrupted CRC32 values (every entry claims `deadbeef`) and an entry whose filename is an illegal byte sequence, both aimed at breaking unzip tooling, though the classes still extract. Inside, `main` is sprayed with `invokedynamic`, a bogus `checkcast` to a class literally named `give up`, opaque `tableswitch` predicates fed by constants that always resolve one way, and dead `athrow` handlers. All of it exists to make decompilers give up, exactly as the author intended, but the JVM runs it fine, so the semantics are intact.

Underneath, it is the same scheme as Task 6 with two edits: the `idx % 5 == 0` case XORs with `4` instead of `2`, and the `idx % 5 == 4` case uses `methodNameHash - classNameHash` (an `isub`) instead of a sum. The final `c` transform is `out[i] = ch ^ ((i & 4) ^ 3)`. Reusing the same approach, caller hashes fixed and validated against the known message strings, recovers the password `c(a(1,77))`: **TsVwBSiA2IDqClTtWg6D6p5cM3k**.

![The Extreme Obf jar uses the same stack-trace-keyed decoder with minor edits, recovered the same way](/img/thm-jvm/04-task7-decode.png)

## Room complete

Seven tasks, from a stack trace on paper to a jar built to defeat decompilers, and not one of them needed more than the JDK and a short harness.

![TryHackMe JVM Reverse Engineering completed, seven of seven tasks](/img/thm-jvm/05-room-complete.png)

## Two takeaways

The easy tier of Java reversing is just `javap`. The constant pool holds every string literal, and `-c` prints the bytecode, so plaintext passwords and simple per character XOR routines fall out without ever starting a decompiler or running the target. Reach for CFR or Procyon only when the control flow is genuinely hostile.

Anti reflection obfuscation that keys its output on the call stack looks intimidating but has a clean weakness: it has to hash something deterministic. Read exactly what the decoder reads (here, the caller frame's class and method name hashCodes), hardcode those values, and reimplement the routine yourself. The decisive step is validating the reimplementation against strings the program already decodes in plain sight, so a correct `Correct!` tells you the recovered password is correct too.

Room solved 100%: 7 tasks, 10 answers.
