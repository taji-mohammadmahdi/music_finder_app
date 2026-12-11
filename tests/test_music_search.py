import sys
import types
import unittest
from unittest.mock import patch

from src.music_search import (
    build_search_queries,
    rank_candidates,
    score_candidate,
    search_music,
)


class SearchQueryTests(unittest.TestCase):
    def test_builds_two_queries_and_preserves_version(self):
        queries = build_search_queries("ELECTROSOULS (Slowed)", "Hardx & NXZE")
        self.assertEqual(len(queries), 2)
        self.assertTrue(all("slowed" in query for query in queries))
        self.assertTrue(all("hardx" in query and "nxze" in query for query in queries))

    def test_empty_title_returns_no_queries(self):
        self.assertEqual(build_search_queries("", "Some Artist"), [])

    def test_version_match_ranks_above_original_version(self):
        slowed = {
            "title": "ELECTROSOULS Slowed",
            "uploader": "Hardx NXZE",
        }
        original = {
            "title": "ELECTROSOULS Original",
            "uploader": "Hardx NXZE",
        }
        self.assertGreater(
            score_candidate("ELECTROSOULS (Slowed)", "Hardx & NXZE", slowed),
            score_candidate("ELECTROSOULS (Slowed)", "Hardx & NXZE", original),
        )

    def test_extra_version_modifier_is_ranked_below_expected_version(self):
        expected = "ELECTROSOULS Slowed"
        artist = "Hardx NXZE"
        exact = {"title": "ELECTROSOULS Slowed", "uploader": "Hardx NXZE"}
        extra = {"title": "ELECTROSOULS Slowed Remix", "uploader": "Hardx NXZE"}
        exact_score = score_candidate(expected, artist, exact)
        extra_score = score_candidate(expected, artist, extra)
        self.assertGreater(exact_score, extra_score)
        self.assertGreaterEqual(exact_score - extra_score, 15)

    def test_rank_deduplicates_urls_and_orders_by_score(self):
        candidates = [
            {"provider": "YouTube", "title": "Song Original", "uploader": "Artist", "url": "https://youtube.com/watch?v=1"},
            {"provider": "SoundCloud", "title": "Song", "uploader": "Artist", "url": "https://soundcloud.com/artist/song"},
            {"provider": "YouTube", "title": "Song", "uploader": "Artist", "url": "https://youtube.com/watch?v=1"},
        ]
        ranked = rank_candidates("Song", "Artist", candidates)
        self.assertEqual(len(ranked), 2)
        self.assertGreaterEqual(ranked[0]["score"], ranked[1]["score"])


class SearchProviderTests(unittest.TestCase):
    def test_provider_failure_does_not_discard_other_provider_results(self):
        calls = []

        class FakeYoutubeDL:
            def __init__(self, options):
                self.options = options

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def extract_info(self, search_term, download=False):
                calls.append(search_term)
                if search_term.startswith("scsearch"):
                    raise RuntimeError("simulated SoundCloud outage")
                return {
                    "entries": [{
                        "id": "video123",
                        "title": "Cheshme Man",
                        "uploader": "Dariush Eghbali",
                    }]
                }

        fake_module = types.SimpleNamespace(YoutubeDL=FakeYoutubeDL)
        with patch.dict(sys.modules, {"yt_dlp": fake_module}):
            results = search_music("Cheshme Man", "Dariush", results_per_query=2)

        self.assertTrue(results)
        self.assertEqual(results[0]["provider"], "YouTube")
        self.assertEqual(results[0]["url"], "https://www.youtube.com/watch?v=video123")
        self.assertEqual(len(calls), 4)

    def test_soundcloud_candidates_use_the_track_permalink(self):
        class FakeYoutubeDL:
            def __init__(self, options):
                pass

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def extract_info(self, search_term, download=False):
                if search_term.startswith("scsearch"):
                    return {"entries": [{
                        "id": "sc-track-1",
                        "title": "ELECTROSOULS Slowed",
                        "uploader": "Hardx & NXZE",
                        "webpage_url": "https://soundcloud.com/hardx-nxze/electrosouls-slowed",
                    }]}
                return {"entries": []}

        fake_module = types.SimpleNamespace(YoutubeDL=FakeYoutubeDL)
        with patch.dict(sys.modules, {"yt_dlp": fake_module}):
            results = search_music("ELECTROSOULS (Slowed)", "Hardx & NXZE")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["provider"], "SoundCloud")
        self.assertEqual(
            results[0]["url"],
            "https://soundcloud.com/hardx-nxze/electrosouls-slowed",
        )


if __name__ == "__main__":
    unittest.main()
