import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from relay import parse, validate, write
from relay.model import (
    Agent, Claim, Document, Header, Item, Ref, Snap, Timestamp,
)

MESSY = """RELAY 1 t 2026-11-29T16:00:00Z @ops
# a comment the writer must drop
AGENT   ops   "Ops"   coordinator

SNAP s   z=1   a="x"   m=0.50   n=9
CLAIM c "x" v=9 conf=0.90 ev=@s bind=@s.n
END records=99
"""

CANONICAL = """RELAY 1 t 2026-11-29T16:00:00Z @ops
AGENT ops "Ops" coordinator
SNAP s a="x" m=0.5 n=9 z=1
CLAIM c "x" v=9 conf=0.9 ev=@s bind=@s.n
END records=3
"""


class TestWriter(unittest.TestCase):
    def test_canonicalizes_messy_input(self):
        doc, errors = parse(MESSY)
        self.assertEqual(errors, [])
        self.assertEqual(write(doc), CANONICAL)

    def test_roundtrip_byte_stable(self):
        doc, _ = parse(CANONICAL)
        once = write(doc)
        doc2, errors2 = parse(once)
        self.assertEqual(errors2, [])
        self.assertEqual(write(doc2), once)
        self.assertEqual(once, CANONICAL)

    def test_end_count_recomputed(self):
        doc, _ = parse(MESSY)
        self.assertIn("END records=3", write(doc))

    def test_snap_fields_sorted(self):
        doc, _ = parse(MESSY)
        snap_line = [l for l in write(doc).split("\n") if l.startswith("SNAP")][0]
        self.assertEqual(snap_line, 'SNAP s a="x" m=0.5 n=9 z=1')

    def test_conf_trailing_zero_stripped_but_decimal_kept(self):
        doc, _ = parse(MESSY)
        self.assertIn("conf=0.9", write(doc))
        doc2 = Document(
            header=Header("t", Timestamp("2026-11-29T16:00:00Z"), Ref("ops")),
            records=[
                Agent("ops", "Ops", "coordinator"),
                Claim("c", "x", Decimal("1"), Ref("ops")),
            ],
        )
        self.assertIn("conf=1.0", write(doc2))

    def test_string_escaping_roundtrip(self):
        doc = Document(
            header=Header("t", Timestamp("2026-11-29T16:00:00Z"), Ref("ops")),
            records=[
                Agent("ops", "Ops", "coordinator"),
                Item("i", 'Quote "and" back\\slash\ttab', Ref("ops"),
                     "open", "stop \"here\""),
            ],
        )
        text = write(doc)
        doc2, errors = parse(text)
        self.assertEqual(errors, [])
        item = doc2.records[1]
        self.assertEqual(item.title, 'Quote "and" back\\slash\ttab')
        self.assertEqual(item.stop, 'stop "here"')
        self.assertEqual(write(doc2), text)

    def test_write_requires_header(self):
        with self.assertRaises(ValueError):
            write(Document())


if __name__ == "__main__":
    unittest.main()
