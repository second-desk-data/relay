import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from relay import parse, validate


def errors_of(text):
    doc, parse_errors = parse(text)
    return validate(doc, parse_errors)


def codes(text):
    return [e.code for e in errors_of(text)]


HEAD = "RELAY 1 t 2026-11-29T16:00:00Z @ops\nAGENT ops \"Ops\" coordinator\n"


class TestValidator(unittest.TestCase):
    def test_valid_document_passes(self):
        text = HEAD + 'SNAP s n=9\nCLAIM c "x" v=9 conf=0.9 ev=@s bind=@s.n\nEND records=3\n'
        self.assertEqual(errors_of(text), [])

    def test_v1_duplicate_id(self):
        text = HEAD + "SNAP s a=1\nSNAP s a=2\nEND records=3\n"
        self.assertIn("E_DUP_ID", codes(text))

    def test_v1_duplicate_cap_pair(self):
        text = HEAD + "CAP @ops browser\nCAP @ops browser\nEND records=3\n"
        self.assertIn("E_DUP_ID", codes(text))

    def test_v2_undef_header_author(self):
        text = ("RELAY 1 t 2026-11-29T16:00:00Z @ghost\n"
                'AGENT ops "Ops" coordinator\nEND records=1\n')
        self.assertIn("E_UNDEF_AGENT", codes(text))

    def test_v3_undef_cap_owner(self):
        text = HEAD + "CAP @ghost browser\nEND records=2\n"
        self.assertIn("E_UNDEF_AGENT", codes(text))

    def test_v4_dec_undef_author(self):
        text = HEAD + 'DEC d at=2026-11-29T09:00:00Z by=@ghost "x" why="y" src=doc:z\nEND records=2\n'
        self.assertIn("E_UNDEF_AGENT", codes(text))

    def test_v4_dec_src_none_rejected(self):
        text = HEAD + 'DEC d at=2026-11-29T09:00:00Z by=@ops "x" why="y" src=none\nEND records=2\n'
        self.assertIn("E_MISSING_FIELD", codes(text))

    def test_v4_dec_src_unresolved_ref(self):
        text = HEAD + 'DEC d at=2026-11-29T09:00:00Z by=@ops "x" why="y" src=@nope\nEND records=2\n'
        self.assertIn("E_UNRESOLVED_REF", codes(text))

    def test_v5_ev_unresolved(self):
        text = HEAD + 'CLAIM c "x" conf=0.9 ev=@nope\nEND records=2\n'
        self.assertIn("E_UNRESOLVED_REF", codes(text))

    def test_v5_ev_none_without_basis(self):
        text = HEAD + 'CLAIM c "x" conf=0.4 ev=none\nEND records=2\n'
        self.assertIn("E_NONE_EVIDENCE", codes(text))

    def test_v5_ev_none_high_conf(self):
        text = HEAD + 'CLAIM c "x" conf=0.9 ev=none basis="a guess"\nEND records=2\n'
        self.assertIn("E_NONE_EVIDENCE", codes(text))

    def test_v5_ev_none_labelled_guess_passes(self):
        text = HEAD + 'CLAIM c "x" conf=0.5 ev=none basis="a guess"\nEND records=2\n'
        self.assertEqual(errors_of(text), [])

    def test_v6_bind_mismatch(self):
        text = HEAD + 'SNAP s n=9\nCLAIM c "x" v=8 conf=0.9 ev=@s bind=@s.n\nEND records=3\n'
        self.assertIn("E_BIND_MISMATCH", codes(text))

    def test_v6_bind_missing_key(self):
        text = HEAD + 'SNAP s n=9\nCLAIM c "x" v=9 conf=0.9 ev=@s bind=@s.zzz\nEND records=3\n'
        self.assertIn("E_UNRESOLVED_REF", codes(text))

    def test_v6_bind_without_value(self):
        text = HEAD + 'SNAP s n=9\nCLAIM c "x" conf=0.9 ev=@s bind=@s.n\nEND records=3\n'
        self.assertIn("E_MISSING_FIELD", codes(text))

    def test_v7_item_undef_owner(self):
        text = HEAD + 'ITEM i "T" owner=@ghost status=open stop="done when filed"\nEND records=2\n'
        self.assertIn("E_UNDEF_AGENT", codes(text))

    def test_v7_empty_stop(self):
        text = HEAD + 'ITEM i "T" owner=@ops status=open stop=""\nEND records=2\n'
        self.assertIn("E_EMPTY_STOP", codes(text))

    def test_v8_count_mismatch(self):
        text = HEAD + "END records=5\n"
        self.assertIn("E_COUNT_MISMATCH", codes(text))

    def test_v10_conf_out_of_range(self):
        text = HEAD + 'CLAIM c "x" conf=1.85 ev=file:X.md\nEND records=2\n'
        self.assertIn("E_BAD_CONF", codes(text))

    def test_v11_time_travel(self):
        text = HEAD + 'DEC d at=2026-11-30T09:00:00Z by=@ops "x" why="y" src=doc:z\nEND records=2\n'
        self.assertIn("E_TIME_TRAVEL", codes(text))

    def test_v12_orphan_ref_in_snap(self):
        text = HEAD + "SNAP s a=@ghost\nEND records=2\n"
        self.assertIn("E_UNRESOLVED_REF", codes(text))

    def test_error_shape_is_machine_readable(self):
        errs = errors_of(HEAD + "END records=5\n")
        self.assertEqual(len(errs), 1)
        d = errs[0].to_dict()
        self.assertEqual(set(d.keys()), {"code", "line", "record", "message"})
        self.assertIsInstance(d["line"], int)


if __name__ == "__main__":
    unittest.main()
