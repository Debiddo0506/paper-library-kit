import os
import sys
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1] / "papers" / "tools"


def load_norm():
    sys.path.insert(0, str(TOOLS))
    with mock.patch.object(sys, "argv", ["x"]):
        import check_core_tags  # noqa: E402
    return check_core_tags.norm


class NormTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.norm = staticmethod(load_norm())

    def same(self, quote, text):
        n = self.norm
        return n(quote).replace(" ", "") in n(text).replace(" ", "")

    def test_ligatures(self):
        self.assertTrue(self.same("efficient fine-tuning", "e\ufb03cient \ufb01ne-tuning"))

    def test_line_break_hyphenation(self):
        self.assertTrue(self.same("retrieval augmented", "re- trieval augmented"))

    def test_soft_hyphen_and_quotes(self):
        self.assertTrue(self.same('the "agent" works', "the \u201cag\u00adent\u201d works"))

    def test_fullwidth(self):
        self.assertTrue(self.same("GPT-4 at 95%", "ＧＰＴ－４ at ９５％"))

    def test_micro_sign_preserved(self):
        self.assertEqual(self.norm("5 \u03bcA"), self.norm("5 \u00b5A"))

    def test_still_strict(self):
        self.assertFalse(self.same("five datasets", "5 datasets"))
        self.assertFalse(self.same("improves accuracy", "reduces accuracy"))


if __name__ == "__main__":
    unittest.main()
