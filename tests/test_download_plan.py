import unittest

from src.download_plan import build_download_order


def candidate(title, score):
    return {"title": title, "score": score}


class DownloadPlanTests(unittest.TestCase):
    def test_selected_candidate_is_always_first(self):
        items = [candidate("Top", 99), candidate("Selected", 88)]
        result = build_download_order(items, 1)
        self.assertEqual([item["title"] for item in result], ["Selected", "Top"])

    def test_only_close_scoring_candidates_are_fallbacks(self):
        items = [
            candidate("Selected", 95),
            candidate("Close", 82),
            candidate("Too weak", 70),
        ]
        result = build_download_order(items, 0)
        self.assertEqual([item["title"] for item in result], ["Selected", "Close"])

    def test_rejects_invalid_selected_index(self):
        with self.assertRaises(IndexError):
            build_download_order([candidate("Song", 90)], 2)


if __name__ == "__main__":
    unittest.main()
