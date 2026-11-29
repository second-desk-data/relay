"""Semantic validation: rules V1 to V12 from SPEC.md section 4."""

from __future__ import annotations

from decimal import Decimal

from .model import (
    MISSING,
    NONE_PTR,
    Agent,
    Cap,
    Claim,
    Dec,
    Document,
    Item,
    Ref,
    RelayError,
    Snap,
)


def _values_equal(a, b) -> bool:
    """Typed equality for binding checks: numbers compare numerically
    across int/Decimal; everything else compares by type and value,
    with str subclasses comparing by their string content."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, Decimal)) and isinstance(b, (int, Decimal)):
        return Decimal(a) == Decimal(b)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_values_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, str) and isinstance(b, str):
        return type(a) is type(b) and str(a) == str(b)
    return a is b or a == b


def _iter_refs(value):
    if isinstance(value, Ref):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _iter_refs(item)


def validate(doc: Document, parse_errors=()) -> list:
    errors = list(parse_errors)
    if doc is None or doc.header is None:
        return errors
    agents = doc.agents()
    by_id = doc.by_id()
    snaps = doc.snaps()

    def err(code, line, record, message):
        errors.append(RelayError(code, line, record, message))

    # V1: unique ids; unique (agent, capability) pairs.
    seen = {}
    for rec in doc.records:
        rid = getattr(rec, "id", None)
        if rid is not None:
            if rid in seen:
                err("E_DUP_ID", rec.line, rid,
                    "duplicate id %r (first used on line %d)" % (rid, seen[rid]))
            else:
                seen[rid] = rec.line
    cap_pairs = {}
    for rec in doc.records:
        if isinstance(rec, Cap):
            pair = (str(rec.agent), rec.name)
            if pair in cap_pairs:
                err("E_DUP_ID", rec.line, None,
                    "duplicate capability %s for agent @%s" % (rec.name, rec.agent))
            cap_pairs[pair] = rec.line

    # V2: header author exists.
    if str(doc.header.author) not in agents:
        err("E_UNDEF_AGENT", doc.header.line, None,
            "header author @%s is not a declared AGENT" % doc.header.author)

    for rec in doc.records:
        if isinstance(rec, Cap):
            # V3
            if str(rec.agent) not in agents:
                err("E_UNDEF_AGENT", rec.line, None,
                    "CAP owner @%s is not a declared AGENT" % rec.agent)
        elif isinstance(rec, Dec):
            # V4
            if str(rec.by) not in agents:
                err("E_UNDEF_AGENT", rec.line, rec.id,
                    "DEC author @%s is not a declared AGENT" % rec.by)
            if rec.src is NONE_PTR or rec.src is None or str(rec.src) == "":
                err("E_MISSING_FIELD", rec.line, rec.id,
                    "DEC src must be a real provenance pointer, not none")
            elif isinstance(rec.src, Ref) and str(rec.src) not in by_id:
                err("E_UNRESOLVED_REF", rec.line, rec.id,
                    "DEC src @%s does not resolve" % rec.src)
            # V11
            if str(rec.at) > str(doc.header.timestamp):
                err("E_TIME_TRAVEL", rec.line, rec.id,
                    "DEC at=%s is later than the document timestamp %s"
                    % (rec.at, doc.header.timestamp))
        elif isinstance(rec, Claim):
            # V10
            if rec.conf < Decimal(0) or rec.conf > Decimal(1):
                err("E_BAD_CONF", rec.line, rec.id,
                    "conf %s is outside [0, 1]" % rec.conf)
            # V5
            if rec.ev is NONE_PTR:
                if rec.basis is None:
                    err("E_NONE_EVIDENCE", rec.line, rec.id,
                        "ev=none requires a basis= assumption statement")
                elif rec.conf > Decimal("0.50"):
                    err("E_NONE_EVIDENCE", rec.line, rec.id,
                        "ev=none requires conf at or below 0.50 (got %s)" % rec.conf)
            elif isinstance(rec.ev, Ref) and str(rec.ev) not in by_id:
                err("E_UNRESOLVED_REF", rec.line, rec.id,
                    "CLAIM ev @%s does not resolve" % rec.ev)
            # V6
            if rec.bind is not None:
                ref, key = rec.bind
                if rec.v is MISSING:
                    err("E_MISSING_FIELD", rec.line, rec.id,
                        "CLAIM with bind= must carry a v= value")
                elif str(ref) not in snaps:
                    err("E_UNRESOLVED_REF", rec.line, rec.id,
                        "CLAIM bind @%s is not a SNAP in this document" % ref)
                elif key not in snaps[str(ref)].fields:
                    err("E_UNRESOLVED_REF", rec.line, rec.id,
                        "CLAIM bind key %r not present in SNAP %s" % (key, ref))
                elif not _values_equal(rec.v, snaps[str(ref)].fields[key]):
                    err("E_BIND_MISMATCH", rec.line, rec.id,
                        "CLAIM v=%r does not equal SNAP %s.%s=%r"
                        % (rec.v, ref, key, snaps[str(ref)].fields[key]))
            # V12 for the claim value itself
            if rec.v is not MISSING:
                for ref in _iter_refs(rec.v):
                    if str(ref) not in by_id:
                        err("E_UNRESOLVED_REF", rec.line, rec.id,
                            "CLAIM v references @%s, which does not resolve" % ref)
        elif isinstance(rec, Item):
            # V7
            if str(rec.owner) not in agents:
                err("E_UNDEF_AGENT", rec.line, rec.id,
                    "ITEM owner @%s is not a declared AGENT" % rec.owner)
            if rec.stop is None or str(rec.stop).strip() == "":
                err("E_EMPTY_STOP", rec.line, rec.id,
                    "ITEM stop condition is empty")
        elif isinstance(rec, Snap):
            # V9 (at least one field; the parser already enforces it,
            # but a programmatically built document may not)
            if not rec.fields:
                err("E_MISSING_FIELD", rec.line, rec.id,
                    "SNAP must carry at least one field")
            # V12
            for key, value in rec.fields.items():
                for ref in _iter_refs(value):
                    if str(ref) not in by_id:
                        err("E_UNRESOLVED_REF", rec.line, rec.id,
                            "SNAP %s.%s references @%s, which does not resolve"
                            % (rec.id, key, ref))

    # V8: record count.
    if doc.end_count is not None and doc.end_count != len(doc.records):
        err("E_COUNT_MISMATCH", doc.end_line, None,
            "END records=%d but the document holds %d records"
            % (doc.end_count, len(doc.records)))
    return errors
