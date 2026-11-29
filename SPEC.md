# Relay Notation — Specification, Version 1

Relay is a line based, deterministic notation for agent state:
snapshots, decisions with provenance, claims with evidence, open items
with stop conditions, and capability manifests. One document is one
snapshot of one subject at one moment. This spec is the whole
language: 26 grammar productions and 12 semantic validation rules.
If a construct is not defined here, it is not Relay.

## 1. Document shape

- UTF-8 text, LF line endings. One record per line.
- Lines beginning with `#` are comments. Blank lines are ignored.
  Neither appears in canonical output.
- A document is exactly one header line, then zero or more records,
  then exactly one end line. Nothing follows the end line.

## 2. Grammar (EBNF; productions numbered for audit)

Lexical productions:

```
 1  docid     = letter , { letter | digit | "-" } ;
 2  id        = letter , { letter | digit | "-" } ;
 3  key       = letter , { letter | digit | "_" | "-" } ;
 4  token     = letter , { letter | digit | "-" | "_" } ;
 5  string    = '"' , { char | escape } , '"' ;
              (* escape = "\" , ( "\" | '"' | "n" | "t" ) ;
                 no other escapes exist; a raw newline can never
                 appear inside a string *)
 6  integer   = [ "-" ] , digit , { digit } ;
 7  decimal   = [ "-" ] , digit , { digit } , "." , digit , { digit } ;
 8  date      = digit4 , "-" , digit2 , "-" , digit2 ;
 9  timestamp = date , "T" , digit2 , ":" , digit2 , ":" , digit2 , "Z" ;
10  ref       = "@" , id ;
11  extptr    = scheme , ":" , ptrchar , { ptrchar } ;
              (* scheme = "file" | "https" | "http" | "doc" ;
                 ptrchar = any of A-Z a-z 0-9 . _ / # ? = & % + - *)
12  pointer   = ref | extptr | "none" ;
13  value     = integer | decimal | string | "true" | "false"
              | date | timestamp | list | ref | token | "none" ;
14  list      = "[" , [ value , { ", " , value } ] , "]" ;
```

Structural productions:

```
15  document  = header , { record } , endrec ;
16  header    = "RELAY" , sp , "1" , sp , docid , sp , timestamp ,
                sp , ref , [ sp , "supersedes" , sp , docid ] ;
17  record    = agentrec | caprec | snaprec | decrec
              | claimrec | itemrec ;
18  agentrec  = "AGENT" , sp , id , sp , string , sp , token ;
19  caprec    = "CAP" , sp , ref , sp , token ,
                [ sp , "limit=" , string ] ;
20  snaprec   = "SNAP" , sp , id , sp , field , { sp , field } ;
21  field     = key , "=" , value ;
22  decrec    = "DEC" , sp , id , sp , "at=" , timestamp ,
                sp , "by=" , ref , sp , string ,
                sp , "why=" , string , sp , "src=" , pointer ;
23  claimrec  = "CLAIM" , sp , id , sp , string ,
                [ sp , "v=" , value ] , sp , "conf=" , decimal ,
                sp , "ev=" , pointer ,
                [ sp , "bind=" , ref , "." , key ] ,
                [ sp , "basis=" , string ] ;
24  itemrec   = "ITEM" , sp , id , sp , string ,
                sp , "owner=" , ref , sp , "status=" , status ,
                sp , "stop=" , string , [ sp , "due=" , date ] ;
25  endrec    = "END" , sp , "records=" , integer ;
26  status    = "open" | "doing" | "blocked" | "done" ;
```

`sp` is exactly one space in canonical output; the parser accepts any
run of spaces or tabs between fields. `letter` is a-z (lowercase
only), `digit` is 0-9, `digit2`/`digit4` are fixed width digit runs.

## 3. Record semantics

- **RELAY (header).** Names the document, when it was written, and
  the agent who wrote it. `supersedes` chains snapshots of the same
  subject, which is how an agent waking up finds the current state:
  follow the chain to the document nothing supersedes.
- **AGENT.** Declares an identity that other records may reference.
  Every agent referenced anywhere in the document must be declared
  in the same document. Identities are never merged implicitly: two
  ids are two agents even if a human knows they are the same.
- **CAP.** A capability manifest entry: what the agent may use
  (a tool, a scope, a venue), with an optional stated limit. CAP
  records carry no id; the pair (agent, capability) is unique.
- **SNAP.** A state snapshot: a named set of typed key/value facts
  true at writing time. Keys are unique within a SNAP. A SNAP is the
  unit a resuming agent loads instead of re reading prose.
- **DEC.** A decision. `by` is the deciding agent, `why` is the
  reason, and `src` is a mandatory provenance pointer: the
  instruction, message, or document the decision came from. A
  decision without a source is not expressible in Relay.
- **CLAIM.** A checkable assertion. `conf` is the writer's stated
  confidence, 0 to 1. `ev` is a mandatory evidence pointer: a ref to
  a record in the same document, or an external pointer. `ev=none`
  is permitted only with a `basis` string stating the assumption,
  and only at `conf` of 0.50 or below: a guess must label itself.
  `v` is an optional stated value. `bind=@snap.key` binds that value
  to a snapshot field: the validator requires them to be equal, so
  altering either side in transit is caught mechanically.
- **ITEM.** An open (or closed) unit of work. `owner` and `stop`
  are mandatory: the agent responsible, and the exact condition
  under which the item closes. An item that cannot state its stop
  condition cannot be written, on purpose.

## 4. Semantic validation rules

A document is valid Relay when it parses under the grammar and
satisfies all twelve rules. The validator reports every violation as
a machine readable error (see §6); it never guesses or repairs.

- **V1 — Unique ids.** AGENT, SNAP, DEC, CLAIM, and ITEM ids share
  one namespace per document and must be unique. (agent, capability)
  pairs must be unique among CAP records.
- **V2 — Author exists.** The header's author ref must be a declared
  AGENT in the same document.
- **V3 — Capability owner exists.** Every CAP ref must be a declared
  AGENT.
- **V4 — Decision provenance.** Every DEC `by` must be a declared
  AGENT; every DEC `src` must be present and non empty; a `src` that
  is a ref must resolve to a record in the document.
- **V5 — Evidence discipline.** Every CLAIM `ev` must be present. A
  ref `ev` must resolve. `ev=none` requires a `basis` field and
  `conf` at or below 0.50.
- **V6 — Binding equality.** A CLAIM with `bind` must carry `v`, the
  referenced SNAP must exist, the key must exist in it, and the two
  values must be equal.
- **V7 — Item completeness.** Every ITEM `owner` must be a declared
  AGENT, `status` must be one of the four grammar values, and `stop`
  must be a non empty string.
- **V8 — Record count.** The END `records=` value must equal the
  number of records between the header and the end line.
- **V9 — Snapshot integrity.** A SNAP carries at least one field,
  and no key repeats within one SNAP.
- **V10 — Confidence range.** Every `conf` is a decimal in
  [0, 1].
- **V11 — Temporal sanity.** A DEC `at` may not be later than the
  header timestamp. An ITEM `due`, when present, is a valid date.
- **V12 — No orphan references.** Any ref appearing as a value inside
  a SNAP field or CLAIM `v` must resolve to a record in the document.

## 5. Canonical encoding

The canonical writer emits, in order: the header; records in their
stored order; the end line with the true record count. Within a
record: fields in grammar order; SNAP fields sorted by key; exactly
one space between fields; strings escaped only where required
(`\`, `"`, newline as `\n`, tab as `\t`); integers without leading
zeros or a plus sign; decimals with no trailing zeros and at least
one digit on each side of the point; lists as `[a, b]` with a comma
and one space. Canonical form is byte stable: parsing canonical
output and writing it again yields identical bytes. Two documents
with equal content have equal canonical bytes, so a diff of canonical
forms is a diff of meaning, which is the property handoffs need.

## 6. Errors

The validator emits JSON: a list of objects with `code`, `line`
(1 based, counting every line of input including comments), `record`
(the record id when known, else null), and `message`. Codes:

- `E_SYNTAX` — a line does not parse under the grammar.
- `E_MISSING_FIELD` — a required field is absent.
- `E_DUP_ID` — V1 violated.
- `E_UNDEF_AGENT` — V2, V3, V4, or V7 reference an undeclared agent.
- `E_UNRESOLVED_REF` — V4, V5, V6, or V12 reference does not resolve.
- `E_NONE_EVIDENCE` — V5: `ev=none` without basis, or above the
  confidence cap.
- `E_BIND_MISMATCH` — V6: bound values differ.
- `E_COUNT_MISMATCH` — V8: END count disagrees with the document.
- `E_EMPTY_STOP` — V7: stop condition missing or empty.
- `E_BAD_CONF` — V10: confidence outside [0, 1].
- `E_TIME_TRAVEL` — V11: a decision dated after its own document.

## 7. Worked example

```
RELAY 1 example-state 2026-11-29T16:00:00Z @ops
AGENT ops "Ops chat agent" coordinator
AGENT jeremy "Jeremy Nicks" owner
CAP @ops browser limit="Patchstack filing only via phone browser"
SNAP counts banked=142 counted=9 held=28 out=105 sent=5
DEC d-scope at=2026-11-29T09:11:00Z by=@jeremy "Out of scope findings are not counted, submitted, or held" why="Rejections would tank the account rejection rate" src=doc:themes-chat-2026-11-29
CLAIM c-counted "Counted bank is 9 findings" v=9 conf=0.95 ev=file:ALLOCATION.md#headline bind=@counts.counted
ITEM i-file-queue "File the 7 remaining counted findings" owner=@ops status=open stop="All 7 findings filed or a named blocker recorded for each"
END records=7
```

## 8. Explicit non goals

Relay does not replace English between agents or with humans. It
does not compress model generated speech and promises no token
savings there. It does not establish truth: it establishes where a
claim's evidence lives, who decided what from which source, and
whether a document still says what it said when it was written.
