# Heartbleed: your first promise in Rattle

You will break a small server in safe Rust, then write one promise in [Rattle](https://github.com/anthropics/rattle) that makes the same bug impossible to build. At the end, a scorecard says what that cost.

## The bug

A heartbeat is a "are you still there?" message. The client sends some bytes, says how many, and the server sends them back. In 2014, OpenSSL believed the "how many" without checking it. Attackers sent a few bytes, asked for thousands, and got whatever was in the server's memory. That was [Heartbleed](https://heartbleed.com).

Our server is a small model of it, not OpenSSL's code. It keeps one 64-byte buffer and reuses it for every customer, as many servers do for speed. A request is a `1`, a two-byte length, then the bytes to send back.

## Rust: safe, tested, and leaking

```sh
cd rust
cargo test
cargo run
```

```
leaky
  Alice gets: user=alice&pin=4921&ok=yes
  The attacker gets: hier=alice&pin=4921&ok=yes
```

The attacker sent `hi`, asked for 26 bytes, and got Alice's PIN. There is no `unsafe` and no crash. Every byte came from inside the buffer, so Rust has nothing to object to. The mistake is one word in [`leaky`](rust/src/lib.rs):

```rust
if count > buffer.len() - 3 {   // leaks: compares with the whole buffer
if count > received - 3 {       // right: compares with what arrived
```

The usual tests pass on both. Finding the leak takes a test with old bytes in the buffer.

## Rattle, step 1: no promise

```sh
cd rattle      # from this folder
bazel build //step1 && bazel-bin/step1/step1
```

This is [the same leaky function](rattle/step1/src/main.rt) with two additions:

```rattle
#[total]
fn reply(buffer: &[u8], received: usize) -> Option<Vec<u8>>
    requires { received ≤ length buffer.now }
```

`#[total]` says that it never panics and always finishes. `requires` is what each caller has to prove. Rattle proves all of it, builds the program, and **the program still leaks Alice's PIN**.

That is the first lesson. A proof covers what you promised, and nobody promised anything about the answer.

## Rattle, step 2: a promise

One more line says what the answer has to be:

```rattle
    ensures { result ≡ specs.answer (take received buffer.now) }
```

In words: the answer depends only on the first `received` bytes. [`specs.answer`](rattle/step2/specs/Lib.antt) says what a right answer is, in five lines.

```sh
bazel build //step2
```

Rattle refuses to build it. The error is long, but this part of it is worth finding:

```
the goal fails, at `known.count.result` = 1, `known.args.received` = 3, `length known.args.buffer.now` = 4
```

That is an attack. Three bytes arrive, they claim one more, and the buffer has a fourth byte from somebody else. Nobody wrote a test for it. It is now [a Rust test](rust/tests/replies.rs), and the leaky version does leak on it.

## Rattle, step 3: the fix

Change `buffer.len()` to `received`, and nothing else:

```sh
bazel build //step3 && bazel-bin/step3/step3
```

```
Alice gets: user=alice&pin=4921&ok=yes
The attacker gets: nothing, the request is refused
```

It builds, so the promise holds for every request and every buffer, not just for the ones we tried.

The proof is in two files:

- [`Invariants.antt`](rattle/step3/proofs/Invariants.antt) says what stays true while the loop runs: the count is within what was received, and the payload so far is the start of the request.
- [`Lib.antt`](rattle/step3/proofs/Lib.antt) helps with what Rattle's automatic prover can't do alone. Here that is one fact: each turn of the loop adds the request's next byte. [`Parsing.antt`](rattle/step3/proofs/Parsing.antt) is a small lemma for it.

## Try it yourself

1. In step 3, change `count > received - 3` to `count > received`, and build. Which numbers does Rattle give you?
2. In step 3, change the last line of `reply` to `None`, so that it refuses everyone. Does the promise notice?

While you work, `bazel run //step3:step3.dev` is a quicker trial. It doesn't replace the build.

## The same promise in Rust, with Verus

[Verus](https://github.com/verus-lang/verus) checks Rust code against written promises. [`reply.rs`](verus/reply.rs) is the fixed function with the same promise, and [`refuse.rs`](verus/refuse.rs) is a server that says no to everyone. A leak test passes on that one, but Verus refuses it, because the promise says what the right answer is, not only what to hide.

```sh
verus --crate-type lib verus/reply.rs     # 2 verified, 0 errors
verus --crate-type lib verus/refuse.rs    # postcondition not satisfied
```

Tried with Verus 0.2026.12.23.

## Scorecard

| | Rust | Rattle |
|---|---|---|
| The leak | Compiles, and the usual tests pass | Refused once the promise is written, with an example attack |
| Panics and endless loops | Can happen at run time | Proved impossible in `reply`, but it can still run out of memory or stack |
| Code for `reply` | 16 lines | The same 16 lines |
| Promise and proof | None | 2 lines of promise, 5 of definitions, 46 of proof |
| Check after an edit | 0.2 s | 6 s for a trial, 8 to 22 s for a build |
| 20,000 replies of 16 KB | 0.21 s | 0.014 s |
| The same in Rust's usual style | 0.006 s | |
| Setup | One installer | Build the compiler (hours), x86-64 Linux only |

Lines leave out comments and blanks. Times are from a shared 4-core cloud machine, and the replies are the median of 11 runs. The Rattle program timed there was built without its proof. Rust is slow on the first of those rows because its optimizer handles that loop badly, not because Rust is slow.

**Rust has a cheaper fix for this bug.** Pass the function only the bytes that arrived, as [`by_design`](rust/src/lib.rs) does. Then there is nothing else to leak. It is shorter and faster than both. But nothing makes the next person do it that way, and nothing would refuse the build if they didn't.

**Would I use Rattle for this at work?** Not today. It is a research preview that Anthropic doesn't maintain, and the design fix costs nothing. I would use the habit it teaches: write down what the answer may depend on, before writing the code.

## Before you start

- Rust: any recent toolchain.
- Rattle: its compiler, built from source and linked as `rattle/RATTLE`. `Dockerfile` and `build-rattle.sh` here do it in Docker, and it takes hours. The first build also proves Rattle's standard library, which took 33 minutes on 4 cores.
- `run.sh` runs all the steps in order.

What a Rattle proof does not cover is in [its threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md).
