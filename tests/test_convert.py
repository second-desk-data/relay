import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from relay import convert_markdown, parse, validate
from relay.model import Dec, Item, Snap

MD = """# Project Ledger

Some prose with a labelled figure: Findings banked: 142 in total.

## Tasks

- [ ] File the remaining reports
- [x] Send the first batch
- Plain bullet, not a task

## Decisions

Decided: route the SQL injection finding to Wordfence

Total cost: 259 dollars across programs.
"""


class TestConverter(unittest.TestCase):
    def setUp(self):
        self.text, self.gaps = convert_markdown(
            MD, source_name="ledger.md", timestamp="2026-11-29T16:00:00Z")
        self.doc, self.parse_errors = parse(self.text)

    def test_output_parses_and_validates(self):
        self.assertEqual(self.parse_errors, [])
        self.assertEqual(validate(self.doc, self.parse_errors), [])

    def test_checkboxes_become_items(self):
        items = [r for r in self.doc.records if isinstance(r, Item)]
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].status, "open")
        self.assertEqual(items[1].status, "done")
        self.assertEqual(items[0].title, "File the remaining reports")

    def test_decision_line_becomes_dec(self):
        decs = [r for r in self.doc.records if isinstance(r, Dec)]
        self.assertEqual(len(decs), 1)
        self.assertIn("Wordfence", decs[0].text)
        self.assertIn("ledger.md", str(decs[0].src))

    def test_labelled_numbers_become_snap_facts(self):
        snaps = [r for r in self.doc.records if isinstance(r, Snap)]
        self.assertEqual(len(snaps), 1)
        values = list(snaps[0].fields.values())
        self.assertIn(142, values)
        self.assertIn(259, values)

    def test_gaps_reported_for_placeholders(self):
        joined = "\n".join(self.gaps)
        self.assertIn("stop condition", joined)
        self.assertIn("unverified", joined)
        self.assertIn("authorship", joined)

    def test_draft_header_comment_present(self):
        self.assertTrue(self.text.startswith("# DRAFT"))

    def test_docid_from_title(self):
        self.assertEqual(self.doc.header.docid, "project-ledger")


if __name__ == "__main__":
    unittest.main()
