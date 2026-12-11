import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from main import _download_order, select_candidate
from src.downloader import _find_mp3_by_id


def candidate(title, score, provider="YouTube"):
    return {
        "provider": provider,
        "title": title,
        "uploader": "Example Artist",
        "url": f"https://example.com/{title.replace(' ', '-')}",
        "score": score,
    }


class CandidateSelectionTests(unittest.TestCase):
    def test_enter_accepts_single_candidate(self):
        with patch("builtins.input", return_value=""):
            self.assertEqual(select_candidate([candidate("Song", 95)]), 0)

    def test_n_skips_single_candidate(self):
        with patch("builtins.input", return_value="n"):
            self.assertIsNone(select_candidate([candidate("Song", 95)]))

    def test_numeric_choice_selects_requested_candidate(self):
        options = [candidate("First", 96), candidate("Second", 91, "SoundCloud")]
        with patch("builtins.input", return_value="2"):
            self.assertEqual(select_candidate(options), 1)

    def test_download_fallback_only_keeps_close_matches(self):
        options = [
            candidate("Selected", 95),
            candidate("Close match", 82, "SoundCloud"),
            candidate("Weak match", 71),
            candidate("Poor match", 60),
        ]
        ordered = _download_order(options, selected_index=0)
        self.assertEqual([item["title"] for item in ordered], ["Selected", "Close match"])

    def test_mp3_lookup_handles_video_id_inside_square_brackets(self):
        with TemporaryDirectory() as temp_dir:
            results_dir = Path(temp_dir)
            expected = results_dir / "ELECTROSOULS [abc123].mp3"
            (results_dir / "Another Track [other].mp3").touch()
            expected.touch()
            with patch("src.downloader.RESULTS_DIR", results_dir):
                self.assertEqual(_find_mp3_by_id("abc123"), expected)

    def test_selected_lower_ranked_candidate_is_tried_first(self):
        options = [candidate("Top", 98), candidate("User selected", 90, "SoundCloud")]
        ordered = _download_order(options, selected_index=1)
        self.assertEqual(ordered[0]["title"], "User selected")
        self.assertEqual(ordered[1]["title"], "Top")


if __name__ == "__main__":
    unittest.main()
