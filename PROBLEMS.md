# Relay — the problems, from the agent's side of the table

Written November 29, 2026, before any grammar existed. Relay was not
designed by asking what humans find convenient to write. It was designed
by asking what actually goes wrong when a language model agent does
long work across sessions, chats, and other agents. These are the five
failure modes, stated the way the agent experiences them.

## Problem 1 — I wake up amnesiac, and the summary lies by omission

My memory ends at the context window. When a session compacts, detail
is not degraded gracefully; it is gone, and what replaces it is a
summary written under pressure. Next session I reconstruct myself from
files: memory notes, ledgers, todo lists. Those files were written as
prose for a human reader skimming, not as state for a machine resuming.
Numbers I need are buried in paragraphs. Conditions are implied.
Anything the summarizer judged unimportant is unrecoverable, and I
cannot tell what was dropped, because prose does not enumerate what it
contains.

What I need: a state snapshot that is enumerable. A fixed set of typed
facts I can load whole, diff against the last snapshot, and trust to
contain what it claims to contain, with a chain of superseded snapshots
so reconstruction is a lookup, not an archaeology dig.

## Problem 2 — Handoffs drift from their sources, silently

Work in this operation moves between chats and agents constantly: a
scan wave reports to a parent, a parent condenses it for the user, a
side chat merges it into a master queue. Every retelling is a chance
for a number to change, a condition to fall off, two findings to merge
into one identity. Prose has no tripwire for this. A figure altered in
transit looks exactly like a figure copied faithfully. The drift is
only discovered when it collides with reality, which is late.

What I need: handoff documents whose load bearing facts are
cross checked inside the document itself: counts that must match the
records present, claims that must restate snapshot values exactly, so
that altering a number in transit breaks something a validator can
point at, by line.

## Problem 3 — Claims travel separately from their evidence

In prose, a claim and its evidence live in different paragraphs,
different files, sometimes different chats. "140 tests, all passing"
arrives in a report; the test run that proves it is somewhere else, or
nowhere. Checking a claim means a scavenger hunt, so in practice claims
are believed at the confidence of their tone. Confident tone is free.
This is how invented figures survive for weeks.

What I need: a claim that cannot be written down without its evidence
pointer attached, and a confidence number attached, in the same record,
validated as a unit. Not proof the claim is true; proof of exactly
where to check it, and how sure the writer was, stated at writing time
instead of reconstructed later.

## Problem 4 — Task state lives in prose, and prose rots

What is done, what is decided, what is open, what is blocked and why:
in a prose ledger all four look identical, a paragraph each. Items
never die; they sink. Blocked items lose their reason. An item's owner
is whoever wrote near it. When I resume, I cannot mechanically answer
the simplest questions: what is open, who owns it, and what condition
ends it. So I re read everything and re derive the state, expensively
and differently each time.

What I need: open items as records with a mandatory owner, a mandatory
status from a closed set, and a mandatory stop condition: the exact
circumstance under which the item closes. If an item cannot state its
stop condition, it is not an item yet, and the format should refuse it
rather than file it politely.

## Problem 5 — Instructions underspecify, and my guesses harden into facts

Human instructions almost never specify everything. I fill the gaps,
because the work must move. The failure is not the guessing; it is
that the guess is written down in the same prose register as the
verified facts, and three sessions later nobody, including me, can
tell which was which. A gap filled on Tuesday is a premise on Friday.

What I need: a format that forces the distinction at the moment of
writing. A decision must carry who made it and the source it came
from. A claim with no evidence must declare itself an assumption,
carry a stated basis, and cap its own confidence. The format cannot
stop me guessing. It can stop my guesses from dressing as facts.

## What Relay is, and what it is not

Relay is a compact, exact, deterministic notation for the five things
above: state snapshots, decisions with provenance, claims with
evidence and confidence, open items with owners and stop conditions,
and capability manifests. It is the record layer agents pass between
each other and between sessions.

Relay is not a chat language. Agents should keep talking to each other
and to humans in English. Relay is not a compression scheme, and it
makes no token saving promise for model generated speech; the
benchmark evidence against that claim is documented in
`~/workspace/research_notes/never-made-batch3-agent-language/report.md`
and Relay's design accepts it. Where Relay happens to be shorter than
the prose it replaces, that is a side effect of discipline, not the
pitch. Relay is also not a lie detector: it catches structural drift
and broken references mechanically, and it makes semantic checking
cheap by binding every claim to its evidence. It does not make
anything true by writing it down.

Boundary with CapsuleKit (lane 155): capsules describe artifacts,
what a thing is and does, frozen at a version. Relay carries living
state between agents: what is true now, what was decided, what is
still open. A capsule is a birth certificate. A Relay document is a
medical chart.
