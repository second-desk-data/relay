import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from relay import parse, validate
from relay.model import (
    Agent, Cap, Claim, Date, Dec, ExtPtr, Item, Ref, Snap, Sym, Timestamp,
)

BASE = """RELAY 1 t 2026-11-29T16:00:00Z @ops
AGENT ops "Ops" coordinator
AGENT jeremy "Jeremy Nicks" owner
END records=2
"""


def parse_clean(text):
    doc, errors = parse(text)
    assert errors == [], errors
    return doc


class TestParser(unittest.TestCase):
    def test_minimal_document(self):
        doc = parse_clean(BASE)
        self.assertEqual(doc.header.docid, "t")
        self.assertEqual(len(doc.records), 2)
        self.assertEqual(doc.end_count, 2)

    def test_all_record_types(self):
        text = """RELAY 1 t 2026-11-29T16:00:00Z @ops supersedes old-doc
AGENT ops "Ops" coordinator
CAP @ops browser limit="phone only"
SNAP s n=3 pi=3.5 when=2026-11-29 at=2026-11-29T10:00:00Z flag=true who=@ops tags=[a, b] note="hi there" sym=sent ptr=file:X.md#y
DEC d at=2026-11-29T09:00:00Z by=@ops "Do it" why="Because" src=doc:chat-1
CLAIM c "A claim" v=3 conf=0.9 ev=@s bind=@s.n
ITEM i "An item" owner=@ops status=blocked stop="Blocker clears" due=2026-12-01
END records=6
"""
        doc = parse_clean(text)
        self.assertEqual(doc.header.supersedes, "old-doc")
        cap = doc.records[1]
        self.assertIsInstance(cap, Cap)
        self.assertEqual(cap.limit, "phone only")
        snap = doc.records[2]
        self.assertIsInstance(snap, Snap)
        self.assertEqual(snap.fields["n"], 3)
        self.assertEqual(snap.fields["pi"], Decimal("3.5"))
        self.assertIsInstance(snap.fields["when"], Date)
        self.assertIsInstance(snap.fields["at"], Timestamp)
        self.assertIs(snap.fields["flag"], True)
        self.assertIsInstance(snap.fields["who"], Ref)
        self.assertEqual(snap.fields["tags"], [Sym("a"), Sym("b")])
        self.assertEqual(snap.fields["note"], "hi there")
        self.assertIsInstance(snap.fields["sym"], Sym)
        self.assertIsInstance(snap.fields["ptr"], ExtPtr)
        dec = doc.records[3]
        self.assertIsInstance(dec, Dec)
        self.assertEqual(dec.src, ExtPtr("doc:chat-1"))
        claim = doc.records[4]
        self.assertIsInstance(claim, Claim)
        self.assertEqual(claim.bind, (Ref("s"), "n"))
        item = doc.records[5]
        self.assertIsInstance(item, Item)
        self.assertEqual(item.status, "blocked")
        self.assertEqual(item.due, Date("2026-12-01"))

    def test_comments_and_blank_lines_ignored(self):
        text = "# a comment\n\n" + BASE + "\n# trailing\n"
        doc = parse_clean(text)
        self.assertEqual(len(doc.records), 2)

    def test_string_escapes(self):
        text = ('RELAY 1 t 2026-11-29T16:00:00Z @ops\n'
                'AGENT ops "Ops \\"chief\\" \\\\ x\\ny" coordinator\n'
                'END records=1\n')
        doc = parse_clean(text)
        self.assertEqual(doc.records[0].name, 'Ops "chief" \\ x\ny')

    def test_bad_escape_is_syntax_error(self):
        text = ('RELAY 1 t 2026-11-29T16:00:00Z @ops\n'
                'AGENT ops "bad \\q" coordinator\n'
                'END records=1\n')
        doc, errors = parse(text)
        self.assertTrue(any(e.code == "E_SYNTAX" for e in errors))

    def test_unterminated_string(self):
        text = ('RELAY 1 t 2026-11-29T16:00:00Z @ops\n'
                'AGENT ops "never closed coordinator\n'
                'END records=1\n')
        doc, errors = parse(text)
        self.assertTrue(any(e.code == "E_SYNTAX" for e in errors))

    def test_unknown_record_type(self):
        text = BASE.replace("END records=2", "WIDGET x\nEND records=2")
        doc, errors = parse(text)
        self.assertTrue(any("unknown record type" in e.message for e in errors))

    def test_record_before_header(self):
        text = 'AGENT ops "Ops" coordinator\n' + BASE
        doc, errors = parse(text)
        self.assertTrue(any(e.code == "E_SYNTAX" for e in errors))

    def test_missing_end(self):
        text = BASE.replace("END records=2\n", "")
        doc, errors = parse(text)
        self.assertTrue(any(e.code == "E_MISSING_FIELD" for e in errors))

    def test_content_after_end(self):
        text = BASE + 'AGENT late "Late" role\n'
        doc, errors = parse(text)
        self.assertTrue(any("after END" in e.message for e in errors))

    def test_duplicate_snap_key_is_syntax_error(self):
        text = BASE.replace("END records=2",
                            "SNAP s a=1 a=2\nEND records=3")
        doc, errors = parse(text)
        self.assertTrue(any("duplicate key" in e.message for e in errors))

    def test_bad_status_rejected(self):
        text = BASE.replace(
            "END records=2",
            'ITEM i "T" owner=@ops status=waiting stop="x"\nEND records=3')
        doc, errors = parse(text)
        self.assertTrue(any(e.code == "E_SYNTAX" for e in errors))

    def test_nested_list_values(self):
        text = BASE.replace("END records=2",
                            'SNAP s m=[[1, 2], ["a b", true]]\nEND records=3')
        doc = parse_clean(text)
        self.assertEqual(doc.records[-1].fields["m"],
                         [[1, 2], ["a b", True]])

    def test_hyphenated_keys(self):
        # Regression: keys share the id charset (hyphens allowed); the
        # first benchmark encodings failed on this and the grammar was
        # widened deliberately (SPEC production 3).
        text = BASE.replace("END records=2",
                            "SNAP s tests-passing=140 line-start=6188\nEND records=3")
        doc = parse_clean(text)
        self.assertEqual(doc.records[-1].fields["tests-passing"], 140)

    def test_negative_and_decimal_numbers(self):
        text = BASE.replace("END records=2",
                            "SNAP s a=-7 b=-0.25 c=1000000\nEND records=3")
        doc = parse_clean(text)
        f = doc.records[-1].fields
        self.assertEqual(f["a"], -7)
        self.assertEqual(f["b"], Decimal("-0.25"))
        self.assertEqual(f["c"], 1000000)


if __name__ == "__main__":
    unittest.main()
