"""Draft converter: markdown artifacts -> draft Relay.

The converter is a drafting tool, not an oracle. It extracts what
markdown makes structural (checkboxes, decision lines, labelled
numbers) and emits a Relay document plus a gap list naming everything
a human or agent must confirm before the draft is trusted: owners and
stop conditions on items, reasons on decisions, and every extracted
snapshot fact (extraction is mechanical and unverified by design).
"""

from __future__ import annotations

import re

from .model import (
    Agent,
    Dec,
    Document,
    ExtPtr,
    Header,
    Item,
    Ref,
    Snap,
    Timestamp,
)
from .writer import write as write_doc

_CHECKBOX_RE = re.compile(r"^\s*[-*] \[( |x|X)\] (.+)$")
_DECISION_RE = re.compile(r"(?i)\b(decided|decision)\b[:\-]?\s+(.+)$")
_LABELLED_RE = re.compile(
    r"^\s*(?:[-*]\s*)?\**([A-Za-z][A-Za-z0-9 /&()'-]{1,44}?)\**\s*:\s*(.+)$")
_NUMBER_RE = re.compile(r"-?\d[\d,]*(\.\d+)?")
_TITLE_RE = re.compile(r"^#\s+(.+)$")


def _slug(text: str, fallback: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    slug = re.sub(r"-+", "-", slug)
    if not slug or not slug[0].isalpha():
        slug = fallback
    return slug[:48].rstrip("-") or fallback


def _key(label: str) -> str:
    key = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    if not key or not key[0].isalpha():
        key = "fact_" + key
    return key[:40].rstrip("_") or "fact"


def convert_markdown(text: str, source_name: str = "document.md",
                     timestamp: str = "2026-01-01T00:00:00Z"):
    """Returns (relay_text, gaps). gaps is a list of strings."""
    gaps = []
    lines = text.split("\n")

    title = None
    for line in lines:
        m = _TITLE_RE.match(line)
        if m:
            title = m.group(1).strip()
            break
    docid = _slug(title or source_name, "draft")

    records = [
        Agent(id="converter", name="Relay converter", role="tool", line=0),
        Agent(id="unassigned", name="Unassigned", role="placeholder", line=0),
    ]
    gaps.append("Document author is the converter; reassign authorship "
                "to the responsible agent before relying on this draft.")

    snap_fields = {}
    item_n = 0
    dec_n = 0
    for lineno, line in enumerate(lines, start=1):
        m = _CHECKBOX_RE.match(line)
        if m:
            item_n += 1
            done = m.group(1).lower() == "x"
            title_text = m.group(2).strip().rstrip(".")
            records.append(Item(
                id="item-%d" % item_n,
                title=title_text[:120],
                owner=Ref("unassigned"),
                status="done" if done else "open",
                stop="Confirm the stop condition for this item",
                line=lineno,
            ))
            gaps.append("ITEM item-%d (line %d): owner is a placeholder "
                        "and the stop condition is a placeholder; both "
                        "must be confirmed." % (item_n, lineno))
            continue
        m = _DECISION_RE.search(line)
        if m and not line.lstrip().startswith("#"):
            dec_n += 1
            records.append(Dec(
                id="dec-%d" % dec_n,
                at=Timestamp(timestamp),
                by=Ref("unassigned"),
                text=m.group(2).strip()[:160],
                why="Draft extracted by converter; confirm the reason",
                src=ExtPtr("file:%s#line-%d" % (source_name, lineno)),
                line=lineno,
            ))
            gaps.append("DEC dec-%d (line %d): decider and reason are "
                        "placeholders; provenance points at the source "
                        "line." % (dec_n, lineno))
            continue
        m = _LABELLED_RE.match(line)
        if m and len(snap_fields) < 24:
            label, rest = m.group(1).strip(), m.group(2)
            num = _NUMBER_RE.search(rest)
            if num:
                key = _key(label)
                if key not in snap_fields:
                    raw = num.group(0).replace(",", "")
                    value = float(raw) if "." in raw else int(raw)
                    from decimal import Decimal
                    snap_fields[key] = Decimal(raw) if "." in raw else value
                    gaps.append("SNAP draft-facts.%s: mechanically "
                                "extracted from line %d; unverified."
                                % (key, lineno))
    if snap_fields:
        records.append(Snap(id="draft-facts", fields=snap_fields, line=0))

    doc = Document(
        header=Header(docid=docid, timestamp=Timestamp(timestamp),
                      author=Ref("converter")),
        records=records,
    )
    header_comments = (
        "# DRAFT — produced by the Relay converter from %s.\n"
        "# %d gap(s) require confirmation; see the converter report.\n"
        % (source_name, len(gaps))
    )
    return header_comments + write_doc(doc), gaps
