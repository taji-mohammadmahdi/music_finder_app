import unittest

from src.recognizer import read_field


class ReadFieldTests(unittest.TestCase):
    def test_dictionary(self):
        self.assertEqual(read_field({"title": "Cheshme Man"}, "title"), "Cheshme Man")

    def test_object(self):
        class Track:
            title = "Cheshme Man"
        self.assertEqual(read_field(Track(), "title"), "Cheshme Man")

    def test_default(self):
        self.assertIsNone(read_field({}, "missing"))


if __name__ == "__main__":
    unittest.main()
