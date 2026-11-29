"""Line parser for Relay v1.

The parser is deliberately strict about shapes and permissive about
whitespace. Every problem is reported as a RelayError with code
E_SYNTAX (or E_MISSING_FIELD when a whole line class is absent); a bad
line never aborts the rest of the document.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from .model import (
    NONE_PTR,
    Agent,
    Cap,
    Claim,
    Date,
    Dec,
    Document,
    ExtPtr,
    Header,
    Item,
    Ref,
    RelayError,
    Snap,
    Sym,
    Timestamp,
)

_ID_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
_KEY_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_TOKEN_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_INT_RE = re.compile(r"^-?\d+$")
_DEC_RE = re.compile(r"^-?\d+\.\d+$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_EXTPTR_RE = re.compile(r"^(file|https|http|doc):[A-Za-z0-9._/#?=&%+-]+$")
_FIELD_RE = re.compile(r"^([a-z][a-z0-9_-]*)=(.*)$", re.DOTALL)


class _LineError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def _scan_words(line: str) -> list:
    """Split a line into words, keeping quoted strings and bracketed
    lists (which may contain spaces) intact as single words."""
    words = []
    i, n = 0, len(line)
    while i < n:
        while i < n and line[i] in " \t":
            i += 1
        if i >= n:
            break
        start = i
        depth = 0
        while i < n:
            c = line[i]
            if c == '"':
                i += 1
                while i < n and line[i] != '"':
                    if line[i] == "\\":
                        i += 1
                    i += 1
                if i >= n:
                    raise _LineError("unterminated string")
                i += 1
                continue
            if c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth < 0:
                    raise _LineError("unbalanced ] in list")
            elif c in " \t" and depth == 0:
                break
            i += 1
        if depth != 0:
            raise _LineError("unbalanced [ in list")
        words.append(line[start:i])
    return words


def _unescape(raw: str) -> str:
    """raw includes the surrounding quotes."""
    body = raw[1:-1]
    out = []
    i = 0
    while i < len(body):
        c = body[i]
        if c == "\\":
            if i + 1 >= len(body):
                raise _LineError("dangling escape at end of string")
            nxt = body[i + 1]
            mapping = {"\\": "\\", '"': '"', "n": "\n", "t": "\t"}
            if nxt not in mapping:
                raise _LineError("unsupported escape \\%s" % nxt)
            out.append(mapping[nxt])
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _split_list_items(inner: str) -> list:
    items = []
    depth = 0
    start = 0
    i = 0
    while i < len(inner):
        c = inner[i]
        if c == '"':
            i += 1
            while i < len(inner) and inner[i] != '"':
                if inner[i] == "\\":
                    i += 1
                i += 1
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
        elif c == "," and depth == 0:
            items.append(inner[start:i].strip())
            start = i + 1
        i += 1
    tail = inner[start:].strip()
    if tail:
        items.append(tail)
    return items


def parse_value(raw: str):
    """Parse one value token into its model representation."""
    if raw.startswith('"'):
        if len(raw) < 2 or not raw.endswith('"'):
            raise _LineError("malformed string value")
        return _unescape(raw)
    if raw.startswith("["):
        if not raw.endswith("]"):
            raise _LineError("malformed list value")
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [parse_value(item) for item in _split_list_items(inner)]
    if raw.startswith("@"):
        rid = raw[1:]
        if not _ID_RE.match(rid):
            raise _LineError("malformed reference %r" % raw)
        return Ref(rid)
    if raw == "true":
        return True
    if raw == "false":
        return False
    if raw == "none":
        return None
    if _TS_RE.match(raw):
        return Timestamp(raw)
    if _DATE_RE.match(raw):
        return Date(raw)
    if _INT_RE.match(raw):
        return int(raw)
    if _DEC_RE.match(raw):
        try:
            return Decimal(raw)
        except InvalidOperation:
            raise _LineError("malformed decimal %r" % raw)
    if _EXTPTR_RE.match(raw):
        return ExtPtr(raw)
    if _TOKEN_RE.match(raw):
        return Sym(raw)
    raise _LineError("unrecognized value %r" % raw)


def parse_pointer(raw: str):
    if raw == "none":
        return NONE_PTR
    if raw.startswith("@"):
        rid = raw[1:]
        if not _ID_RE.match(rid):
            raise _LineError("malformed reference %r" % raw)
        return Ref(rid)
    if _EXTPTR_RE.match(raw):
        return ExtPtr(raw)
    raise _LineError("malformed pointer %r" % raw)


def _expect_id(raw: str, what: str) -> str:
    if not _ID_RE.match(raw):
        raise _LineError("malformed %s id %r" % (what, raw))
    return raw


def _expect_ref(raw: str, what: str) -> Ref:
    if not raw.startswith("@") or not _ID_RE.match(raw[1:]):
        raise _LineError("malformed %s reference %r" % (what, raw))
    return Ref(raw[1:])


def _expect_string(raw: str, what: str) -> str:
    if not raw.startswith('"'):
        raise _LineError("%s must be a quoted string" % what)
    return _unescape(raw)


def _named(words: list) -> dict:
    """Split words into (positional, {key: raw-value}) preserving the
    raw value text for parse_value."""
    positional = []
    named = {}
    for w in words:
        m = _FIELD_RE.match(w)
        if m and not w.startswith('"'):
            named[m.group(1)] = m.group(2)
        else:
            positional.append(w)
    return positional, named


def _parse_header(words, lineno):
    # RELAY 1 docid timestamp @author [supersedes docid]
    if len(words) < 5:
        raise _LineError("header needs: RELAY 1 <docid> <timestamp> <@author>")
    if words[1] != "1":
        raise _LineError("unsupported Relay version %r" % words[1])
    docid = words[2]
    if not _ID_RE.match(docid):
        raise _LineError("malformed docid %r" % docid)
    if not _TS_RE.match(words[3]):
        raise _LineError("malformed header timestamp %r" % words[3])
    author = _expect_ref(words[4], "header author")
    supersedes = None
    rest = words[5:]
    if rest:
        if len(rest) == 2 and rest[0] == "supersedes" and _ID_RE.match(rest[1]):
            supersedes = rest[1]
        else:
            raise _LineError("malformed header tail; expected: supersedes <docid>")
    return Header(docid=docid, timestamp=Timestamp(words[3]), author=author,
                  supersedes=supersedes, line=lineno)


def _parse_agent(words, lineno):
    if len(words) != 4:
        raise _LineError("AGENT needs: AGENT <id> \"<name>\" <role>")
    rid = _expect_id(words[1], "agent")
    name = _expect_string(words[2], "agent name")
    if not _TOKEN_RE.match(words[3]):
        raise _LineError("malformed agent role %r" % words[3])
    return Agent(id=rid, name=name, role=words[3], line=lineno)


def _parse_cap(words, lineno):
    if len(words) not in (3, 4):
        raise _LineError("CAP needs: CAP <@agent> <capability> [limit=\"...\"]")
    agent = _expect_ref(words[1], "capability owner")
    if not _TOKEN_RE.match(words[2]):
        raise _LineError("malformed capability name %r" % words[2])
    limit = None
    if len(words) == 4:
        m = _FIELD_RE.match(words[3])
        if not m or m.group(1) != "limit":
            raise _LineError("CAP optional field must be limit=")
        limit = _expect_string(m.group(2), "capability limit")
    return Cap(agent=agent, name=words[2], limit=limit, line=lineno)


def _parse_snap(words, lineno):
    if len(words) < 3:
        raise _LineError("SNAP needs at least one field")
    rid = _expect_id(words[1], "snap")
    fields = {}
    for w in words[2:]:
        m = _FIELD_RE.match(w)
        if not m:
            raise _LineError("SNAP field must be key=value, got %r" % w)
        key, raw = m.group(1), m.group(2)
        if key in fields:
            raise _LineError("duplicate key %r in one SNAP" % key)
        fields[key] = parse_value(raw)
    return Snap(id=rid, fields=fields, line=lineno)


def _parse_dec(words, lineno):
    if len(words) < 5:
        raise _LineError("DEC is missing fields")
    rid = _expect_id(words[1], "decision")
    positional, named = _named(words[2:])
    for req in ("at", "by", "why", "src"):
        if req not in named:
            raise _LineError("DEC missing required field %s=" % req)
    if len(positional) != 1:
        raise _LineError("DEC needs exactly one quoted decision text")
    if not _TS_RE.match(named["at"]):
        raise _LineError("malformed DEC at= timestamp")
    by = _expect_ref(named["by"], "decision author")
    text = _expect_string(positional[0], "decision text")
    why = _expect_string(named["why"], "decision reason") \
        if named["why"].startswith('"') else None
    if why is None:
        raise _LineError("DEC why= must be a quoted string")
    src = parse_pointer(named["src"])
    return Dec(id=rid, at=Timestamp(named["at"]), by=by, text=text,
               why=why, src=src, line=lineno)


def _parse_claim(words, lineno):
    if len(words) < 4:
        raise _LineError("CLAIM is missing fields")
    rid = _expect_id(words[1], "claim")
    positional, named = _named(words[2:])
    for req in ("conf", "ev"):
        if req not in named:
            raise _LineError("CLAIM missing required field %s=" % req)
    if len(positional) != 1:
        raise _LineError("CLAIM needs exactly one quoted statement")
    text = _expect_string(positional[0], "claim statement")
    if not _DEC_RE.match(named["conf"]) and not _INT_RE.match(named["conf"]):
        raise _LineError("CLAIM conf= must be a number")
    try:
        conf = Decimal(named["conf"])
    except InvalidOperation:
        raise _LineError("malformed CLAIM conf=")
    ev = parse_pointer(named["ev"])
    v = parse_value(named["v"]) if "v" in named else _missing()
    bind = None
    if "bind" in named:
        raw = named["bind"]
        if "." not in raw:
            raise _LineError("CLAIM bind= must be @snap.key")
        refpart, key = raw.rsplit(".", 1)
        ref = _expect_ref(refpart, "claim bind")
        if not _KEY_RE.match(key):
            raise _LineError("malformed bind key %r" % key)
        bind = (ref, key)
    basis = None
    if "basis" in named:
        basis = _expect_string(named["basis"], "claim basis")
    return Claim(id=rid, text=text, conf=conf, ev=ev, v=v, bind=bind,
                 basis=basis, line=lineno)


def _missing():
    from .model import MISSING
    return MISSING


def _parse_item(words, lineno):
    if len(words) < 4:
        raise _LineError("ITEM is missing fields")
    rid = _expect_id(words[1], "item")
    positional, named = _named(words[2:])
    for req in ("owner", "status", "stop"):
        if req not in named:
            raise _LineError("ITEM missing required field %s=" % req)
    if len(positional) != 1:
        raise _LineError("ITEM needs exactly one quoted title")
    title = _expect_string(positional[0], "item title")
    owner = _expect_ref(named["owner"], "item owner")
    status = named["status"]
    if status not in ("open", "doing", "blocked", "done"):
        raise _LineError("ITEM status must be open|doing|blocked|done")
    stop = _expect_string(named["stop"], "item stop condition") \
        if named["stop"].startswith('"') else None
    if stop is None:
        raise _LineError("ITEM stop= must be a quoted string")
    due = None
    if "due" in named:
        if not _DATE_RE.match(named["due"]):
            raise _LineError("malformed ITEM due= date")
        due = Date(named["due"])
    return Item(id=rid, title=title, owner=owner, status=status,
                stop=stop, due=due, line=lineno)


_RECORD_PARSERS = {
    "AGENT": _parse_agent,
    "CAP": _parse_cap,
    "SNAP": _parse_snap,
    "DEC": _parse_dec,
    "CLAIM": _parse_claim,
    "ITEM": _parse_item,
}


def parse(text: str):
    """Parse Relay text. Returns (Document, [RelayError])."""
    errors = []
    doc = Document()
    lines = text.split("\n")
    seen_header = False
    seen_end = False
    for lineno, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if seen_end:
            errors.append(RelayError("E_SYNTAX", lineno, None,
                                     "content after END line"))
            continue
        try:
            words = _scan_words(line)
        except _LineError as exc:
            errors.append(RelayError("E_SYNTAX", lineno, None, exc.message))
            continue
        keyword = words[0]
        try:
            if keyword == "RELAY":
                if seen_header:
                    raise _LineError("duplicate RELAY header")
                doc.header = _parse_header(words, lineno)
                seen_header = True
            elif keyword == "END":
                if len(words) != 2:
                    raise _LineError("END needs: END records=<n>")
                m = _FIELD_RE.match(words[1])
                if not m or m.group(1) != "records" or not _INT_RE.match(m.group(2)):
                    raise _LineError("END needs: END records=<n>")
                doc.end_count = int(m.group(2))
                doc.end_line = lineno
                seen_end = True
            elif keyword in _RECORD_PARSERS:
                if not seen_header:
                    raise _LineError("record before RELAY header")
                rec = _RECORD_PARSERS[keyword](words, lineno)
                doc.records.append(rec)
            else:
                raise _LineError("unknown record type %r" % keyword)
        except _LineError as exc:
            rid = words[1] if len(words) > 1 and _ID_RE.match(words[1] or "") else None
            errors.append(RelayError("E_SYNTAX", lineno, rid, exc.message))
    if not seen_header:
        errors.append(RelayError("E_MISSING_FIELD", 1, None,
                                 "document has no RELAY header"))
    if not seen_end:
        errors.append(RelayError("E_MISSING_FIELD", len(lines), None,
                                 "document has no END line"))
    return doc, errors
