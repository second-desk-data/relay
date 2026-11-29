"""Canonical writer: structured objects back to Relay text.

Canonical form is byte stable (SPEC.md section 5): parsing canonical
output and writing it again yields identical bytes.
"""

from __future__ import annotations

from decimal import Decimal

from .model import (
    MISSING,
    NONE_PTR,
    Agent,
    Cap,
    Claim,
    Date,
    Dec,
    Document,
    ExtPtr,
    Item,
    Ref,
    Snap,
    Sym,
    Timestamp,
)


def _escape(text: str) -> str:
    out = []
    for c in text:
        if c == "\\":
            out.append("\\\\")
        elif c == '"':
            out.append('\\"')
        elif c == "\n":
            out.append("\\n")
        elif c == "\t":
            out.append("\\t")
        else:
            out.append(c)
    return '"' + "".join(out) + '"'


def _decimal_text(d: Decimal) -> str:
    text = format(d, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        text = "0"
    if "." not in text:
        text += ".0" if False else ""  # integers stay integers; conf handled by caller
    return text


def _conf_text(d: Decimal) -> str:
    text = _decimal_text(d)
    if "." not in text:
        text += ".0"
    return text


def write_value(value) -> str:
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Ref):
        return "@" + str(value)
    if isinstance(value, (ExtPtr, Date, Timestamp, Sym)):
        return str(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, Decimal):
        return _decimal_text(value)
    if isinstance(value, list):
        return "[" + ", ".join(write_value(v) for v in value) + "]"
    if isinstance(value, str):
        return _escape(value)
    raise TypeError("cannot write value %r" % (value,))


def _pointer_text(ptr) -> str:
    if ptr is NONE_PTR:
        return "none"
    if isinstance(ptr, Ref):
        return "@" + str(ptr)
    return str(ptr)


def write_record(rec) -> str:
    if isinstance(rec, Agent):
        return "AGENT %s %s %s" % (rec.id, _escape(rec.name), rec.role)
    if isinstance(rec, Cap):
        line = "CAP @%s %s" % (rec.agent, rec.name)
        if rec.limit is not None:
            line += " limit=" + _escape(rec.limit)
        return line
    if isinstance(rec, Snap):
        parts = ["SNAP", rec.id]
        for key in sorted(rec.fields.keys()):
            parts.append("%s=%s" % (key, write_value(rec.fields[key])))
        return " ".join(parts)
    if isinstance(rec, Dec):
        return 'DEC %s at=%s by=@%s %s why=%s src=%s' % (
            rec.id, rec.at, rec.by, _escape(rec.text),
            _escape(rec.why), _pointer_text(rec.src))
    if isinstance(rec, Claim):
        parts = ["CLAIM", rec.id, _escape(rec.text)]
        if rec.v is not MISSING:
            parts.append("v=" + write_value(rec.v))
        parts.append("conf=" + _conf_text(rec.conf))
        parts.append("ev=" + _pointer_text(rec.ev))
        if rec.bind is not None:
            parts.append("bind=@%s.%s" % (rec.bind[0], rec.bind[1]))
        if rec.basis is not None:
            parts.append("basis=" + _escape(rec.basis))
        return " ".join(parts)
    if isinstance(rec, Item):
        line = 'ITEM %s %s owner=@%s status=%s stop=%s' % (
            rec.id, _escape(rec.title), rec.owner, rec.status,
            _escape(rec.stop))
        if rec.due is not None:
            line += " due=" + str(rec.due)
        return line
    raise TypeError("cannot write record %r" % (rec,))


def write(doc: Document) -> str:
    if doc.header is None:
        raise ValueError("document has no header")
    h = doc.header
    head = "RELAY 1 %s %s @%s" % (h.docid, h.timestamp, h.author)
    if h.supersedes:
        head += " supersedes " + h.supersedes
    lines = [head]
    lines.extend(write_record(rec) for rec in doc.records)
    lines.append("END records=%d" % len(doc.records))
    return "\n".join(lines) + "\n"
