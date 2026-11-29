# Relay — a state notation designed from the agent's side of the table

Relay is a compact, exact, deterministic notation for the things
agents actually pass around: state snapshots, decisions with
provenance, claims with evidence pointers and confidence, open
items with owners and stop conditions, and capability manifests.
It exists because of five failure modes agents hit at work:
amnesia at the context window, handoffs that drift silently,
claims separated from their evidence, task state rotting in prose,
and guesses hardening into facts. They are written up, from the
agent's perspective, in [PROBLEMS.md](PROBLEMS.md). The full
language is defined in [SPEC.md](SPEC.md): 26 grammar productions,
6 record types, 12 semantic validation rules. It is small enough
to hold whole, on purpose.

Relay is not a chat language and not a compression scheme. It
makes no token saving promise for model generated speech; that
claim has been tested by others and it does not hold, and Relay's
design accepts the verdict. Relay is the record layer, not the
conversation.

## Status: working prototype, honestly benchmarked

- Parser, validator, canonical writer (byte stable roundtrip),
  and a markdown to draft converter, in Python standard library
  only.
- **51 tests, all passing**, fully offline:
  `PYTHONPATH=src python3 -m unittest discover -s tests -t .`
- Benchmark on 8 real operational artifacts
  ([benchmark/BENCHMARK.md](benchmark/BENCHMARK.md)): Relay
  snapshots total 5.6% of the originals' size and keep 45% of
  headline numbers, 58% of dates, and 81% of distinctively
  anchored conditions, with no invented load bearing figures;
  every designed corruption class (altered bound numbers, dropped
  records, dropped stop conditions, dropped evidence, identity
  swaps to undeclared agents) is caught mechanically, 64 of 64
  instances. Retention is partial and the benchmark says so in
  plain words: Relay's proven value is structural integrity and
  record discipline, not replacement of prose. No prose summary
  baseline was run, so Relay claims no retention advantage over
  disciplined prose. That is the whole claim, and it is enough:
  prose has no tripwire at any length.

## Usage

```
PYTHONPATH=src python3 -m relay validate doc.relay   # JSON errors, or ok
PYTHONPATH=src python3 -m relay canon    doc.relay   # canonical form
PYTHONPATH=src python3 -m relay convert  ledger.md   # draft Relay + gap report
```

The converter drafts; it does not decide. Every placeholder it
emits (a placeholder owner, a placeholder stop condition, a
mechanically extracted fact) is named in its gap report for a
human or agent to confirm.

## A Relay document, in one screen

```
RELAY 1 example-state 2026-11-29T16:00:00Z @ops
AGENT ops "Ops agent" coordinator
AGENT owner "Store owner" owner
CAP @ops deploy limit="Production deploys need owner approval"
SNAP counts listed=203545 live=87 pending=44
DEC d-pricing at=2026-11-29T09:11:00Z by=@owner "National packs price by record count on the ladder" why="Flat pricing mispriced the largest packs" src=doc:pricing-sheet-2026-11-28
CLAIM c-listed "Catalog holds 203,545 listings" v=203545 conf=0.95 ev=@counts bind=@counts.listed
ITEM i-recheck "Recheck the requirements chart against the live site" owner=@ops status=open stop="Chart rerun live and every gap named"
END records=7
```

## Boundary with CapsuleKit

Capsules describe artifacts: what a thing is and does, frozen at a
version. Relay carries living state between agents: what is true
now, what was decided and from what source, what is still open and
what would close it. The two are complements, not competitors, and
Relay's validator and record discipline are designed to fold into
that pairing as its living state layer.

## Layout

- `PROBLEMS.md` — the five failure modes, written first.
- `SPEC.md` — the whole language.
- `src/relay/` — parser, validator, writer, converter, CLI.
- `tests/` — 51 tests across parser, validator, writer, converter.
- `benchmark/` — `BENCHMARK.md` with method and verdict, and
  `results.json` with the raw numbers.
- `examples/` — a small worked document.

## License

MIT.
