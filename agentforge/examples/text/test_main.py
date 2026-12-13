import unittest

from main import analyze


class TextTests(unittest.TestCase):
    def test_case_and_limit(self):
        self.assertEqual(analyze("Go go! Home", 1)["top"], [("go", 2)])

    def test_unicode(self):
        self.assertEqual(analyze("سلام\nسلام")["top"], [("سلام", 2)])

    def test_empty(self):
        self.assertEqual(analyze(""), {"lines": 0, "words": 0, "top": []})

    def test_negative_limit(self):
        with self.assertRaises(ValueError):
            analyze("test", -1)


if __name__ == "__main__":
    unittest.main()
