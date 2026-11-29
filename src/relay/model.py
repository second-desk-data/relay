"""Data model for Relay documents.

Values inside SNAP fields and CLAIM ``v`` use Python natives plus a few
``str`` subclasses that remember how they were written, so the canonical
writer can reproduce them bare or quoted correctly:

- ``Ref``      an internal reference, written ``@id``
- ``ExtPtr``   an external pointer, written ``scheme:path``
- ``Date``     a bare ``YYYY-MM-DD``
- ``Timestamp`` a bare ISO-8601 UTC timestamp
- ``Sym``      a bare symbolic token (an enum-like word)
- ``str``      a quoted string
- ``int``, ``decimal.Decimal``, ``bool``, ``list``, ``None`` (``none``)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Optional


class Ref(str):
    """Internal record reference, stored without the leading @."""


class ExtPtr(str):
    """External pointer, stored whole, e.g. file:LEDGER.md#counts."""


class Date(str):
    """A bare calendar date."""


class Timestamp(str):
    """A bare ISO-8601 UTC timestamp."""


class Sym(str):
    """A bare symbolic token value."""


class _NonePtr:
    """Sentinel for the literal pointer ``none`` (CLAIM ev / DEC src)."""

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return "none"


NONE_PTR = _NonePtr()


class _Missing:
    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return "<missing>"


MISSING = _Missing()


@dataclass
class RelayError:
    code: str
    line: int
    record: Optional[str]
    message: str

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "line": self.line,
            "record": self.record,
            "message": self.message,
        }


@dataclass
class Header:
    docid: str
    timestamp: Timestamp
    author: Ref
    supersedes: Optional[str] = None
    line: int = 0


@dataclass
class Agent:
    id: str
    name: str
    role: str
    line: int = 0


@dataclass
class Cap:
    agent: Ref
    name: str
    limit: Optional[str] = None
    line: int = 0


@dataclass
class Snap:
    id: str
    fields: dict = field(default_factory=dict)
    line: int = 0


@dataclass
class Dec:
    id: str
    at: Timestamp
    by: Ref
    text: str
    why: str
    src: Any  # Ref | ExtPtr | NONE_PTR
    line: int = 0


@dataclass
class Claim:
    id: str
    text: str
    conf: Decimal
    ev: Any  # Ref | ExtPtr | NONE_PTR
    v: Any = MISSING
    bind: Optional[tuple] = None  # (Ref, key)
    basis: Optional[str] = None
    line: int = 0


@dataclass
class Item:
    id: str
    title: str
    owner: Ref
    status: str
    stop: str
    due: Optional[Date] = None
    line: int = 0


@dataclass
class Document:
    header: Optional[Header] = None
    records: list = field(default_factory=list)
    end_count: Optional[int] = None
    end_line: int = 0

    def agents(self) -> dict:
        return {r.id: r for r in self.records if isinstance(r, Agent)}

    def by_id(self) -> dict:
        out = {}
        for r in self.records:
            rid = getattr(r, "id", None)
            if rid is not None:
                out.setdefault(rid, r)
        return out

    def snaps(self) -> dict:
        return {r.id: r for r in self.records if isinstance(r, Snap)}
