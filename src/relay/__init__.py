"""Relay v1 — a deterministic notation for agent state.

Public API:
    parse(text) -> (Document, [RelayError])
    validate(doc, parse_errors=()) -> [RelayError]
    write(doc) -> canonical Relay text (str)
    convert_markdown(text, source_name, timestamp) -> (relay_text, gaps)
"""

from .model import (
    NONE_PTR,
    MISSING,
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
from .parser import parse
from .validator import validate
from .writer import write
from .convert import convert_markdown

__version__ = "1.0.0"

__all__ = [
    "parse",
    "validate",
    "write",
    "convert_markdown",
    "RelayError",
    "Document",
    "Header",
    "Agent",
    "Cap",
    "Snap",
    "Dec",
    "Claim",
    "Item",
    "Ref",
    "ExtPtr",
    "Date",
    "Timestamp",
    "Sym",
    "NONE_PTR",
    "MISSING",
]
