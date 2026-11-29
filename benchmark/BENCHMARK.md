# Relay Benchmark — Results

Run November 29, 2026, against the code in this lane as committed.
Reproduce with: `python3 benchmark/benchmark.py` (writes
`benchmark/results.json`). Method is documented in the script's
docstring and summarized below; nothing in this file is rounded
beyond the four decimals the script reports.

## Setup

Eight real operational artifacts (listed in `artifacts.json`): the
WordPress lane's allocation ledger, shelf campaign ledger, routing
plan, wave 3 handoff report, known checks ledger, and one filing
record; the dispute kit's lane file; and SealPath's claims register.
Each was encoded in Relay by hand (`encodings/`), as a state snapshot
of what a resuming agent needs, not a transcription. All eight
encodings validate clean under the shipped validator.

Facts were extracted mechanically and identically from both sides:
numbers (dates extracted separately as canonical dates and scrubbed
from numbers first), dates, marked identities (backticked tokens and
CVE ids in prose; bare tokens in Relay), and condition lines (a
condition counts as retained when a distinctive anchor — an
identifier, a date, or a number outside the source's ten most
frequent — survives). Tokens are estimated as ceil(chars/4) on both
sides. No disciplined prose summary baseline was constructed;
retention is measured against the originals themselves, and that
limitation stands.

## Retention and size

| Artifact | Numbers, headline | Numbers, full | Dates | Conditions (anchored) | No invented numbers | Token ratio |
|---|---|---|---|---|---|---|
| allocation | 0.425 | 0.0747 | 0.2857 | 200/205 | 0.90 | 0.0187 |
| shelf-campaign | 0.3889 | 0.105 | 1.0 | 1/4 | 0.92 | 0.0651 |
| routing | 0.5676 | 0.2143 | 0.5 | 7/17 | 0.913 | 0.0739 |
| wave3 | 0.8182 | 0.6481 | 1.0 | 2/4 | 0.9459 | 0.3503 |
| known-checks | 0.1765 | 0.0339 | 0.5 | 0/26 | 0.75 | 0.0223 |
| submission-13 | 0.5333 | 0.3913 | 1.0 | 1/1 | 0.6923 | 0.2046 |
| lane153 | 0.4815 | 0.5172 | 1.0 | 0/2 | 0.8333 | 0.2958 |
| claims-register | 0.5 | 0.3659 | 1.0 | 0/1 | 0.8333 | 0.1996 |
| **Aggregate** | **0.4549** | **0.161** | **0.5789** | **211/260 = 0.8115** | — | **0.0555** |

Totals: 61,709 estimated tokens of prose became 3,427 tokens of
Relay (5.55%). Of 395 condition lines across the artifacts, 260
carried a distinctive anchor and 135 were pure prose conditions with
nothing Relay can bind to; those 135 are counted, not scored.

Marked identity retention is effectively zero and is reported, not
buried: names 0.0047 and symbols 0.0 against the full texts. The
marked identities in these artifacts are per finding handler names,
test paths, and file names, hundreds of them, and a state snapshot
does not transcribe them; it points at the files that hold them.
Headline zones carry almost no marked identities at all (denominators
of 0 to 22, mostly 0 to 1), so headline identity recall is not a
meaningful measure for these artifacts.

The "no invented numbers" column is numbers precision: the share of
numbers in each Relay encoding that appear in its source. The
Relay only numbers are the confidences (metadata the format adds on
purpose), the END record counts, and, in submission-13, two facts
imported from the allocation ledger (the section number 4.7 and
CWE 862's digits). No load bearing figure in any encoding was
invented.

## Corruption catch rate

Ten mechanical corruptions were applied to each of the eight
canonical encodings (80 instances). "Caught" means the parser and
validator together report at least one error.

| Corruption | Designed to catch | Caught |
|---|---|---|
| Alter a bound number (snapshot side) | yes | 8/8 |
| Drop an item's stop condition | yes | 8/8 |
| Drop a claim's evidence pointer | yes | 8/8 |
| Repoint evidence at a missing record | yes | 8/8 |
| Swap an owner for an undeclared agent | yes | 8/8 |
| Drop a whole record | yes | 8/8 |
| Push a confidence above 1 | yes | 8/8 |
| Duplicate a record id | yes | 8/8 |
| Alter an unbound number in place | **no** | 0/8 |
| Swap an owner for another declared agent | **no** | 0/8 |

64 of 64 designed instances caught. 0 of 16 undesignated instances
caught, exactly as the design predicts: Relay detects structural
drift and broken references, and it does not detect a plausible
value edited in place or a reassignment between two legitimate
agents. Those two classes are what evidence pointers and human
review are for, and the format says so in its spec.

## Verdict, in plain words

Retention is not clearly better than disciplined prose, and this
benchmark does not pretend otherwise. A Relay snapshot of these
artifacts keeps 45% of the headline numbers, 58% of the dates, and
16% of all numbers, at 5.6% of the size. That is a lossy summary,
comparable in spirit to what a careful prose summary keeps, and no
prose summary baseline was run to claim otherwise. On the retention
axis alone, Relay is not a product.

What the benchmark does prove, decisively, is the other half of the
design: structural integrity. Every corruption class Relay was built
to catch, it caught, in every document, including the exact drift
modes that motivated it (a number altered in transit, a condition
dropped, a record lost, evidence unhooked). Prose catches none of
these, at any length, ever. And the encodings invented nothing:
every load bearing number traces to its source.

So the honest landing is the one the lane was told to expect if the
numbers came out this way. Relay is not a standalone sellable
replacement for prose ledgers. Its value is the validator and the
record discipline, used as a thin state layer alongside the prose,
and as the living state companion to CapsuleKit's artifact capsules:
capsules say what a thing is, Relay says what is true now, and the
validator is the part that earns its keep either way. No sales
drafts were written, per the rule set before the benchmark ran:
drafts only on a clear win, and retention was not one.
