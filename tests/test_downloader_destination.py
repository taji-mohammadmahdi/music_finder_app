import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.downloader import _find_mp3_by_id, download_audio


class FakeYoutubeDL:
    last_options = None

    def __init__(self, options):
        self.options = options
        FakeYoutubeDL.last_options = options

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def extract_info(self, url, download=False):
        self.options["progress_hooks"][0]({
            "status": "downloading",
            "downloaded_bytes": 50,
            "total_bytes": 100,
            "speed": 25,
            "eta": 2,
            "filename": "song.webm",
        })
        self.options["progress_hooks"][0]({
            "status": "finished",
            "downloaded_bytes": 100,
            "total_bytes": 100,
            "filename": "song.webm",
        })
        info = {"id": "video123", "title": "Song"}
        converted_file = Path(self.prepare_filename(info)).with_suffix(".mp3")
        converted_file.touch()
        return info

    def prepare_filename(self, info):
        template = self.options["outtmpl"]
        return template.replace("%(title).180B", info["title"]).replace("%(id)s", info["id"]).replace("%(ext)s", "webm")


class DownloaderDestinationTests(unittest.TestCase):
    def test_download_writes_to_user_selected_directory_and_reports_progress(self):
        fake_module = types.SimpleNamespace(YoutubeDL=FakeYoutubeDL)
        reports = []
        with TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "Chosen folder"
            destination.mkdir()
            expected = (destination / "Song [video123].mp3").resolve()
            with patch.dict(sys.modules, {"yt_dlp": fake_module}):
                result = download_audio(
                    "https://youtube.com/watch?v=video123",
                    output_dir=destination,
                    progress_callback=reports.append,
                )

            self.assertEqual(result, expected)
            self.assertIn(str(destination.resolve()), FakeYoutubeDL.last_options["outtmpl"])
            self.assertEqual(len(reports), 2)
            self.assertEqual(reports[0]["percent"], 50.0)

    def test_mp3_lookup_uses_the_requested_directory(self):
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            expected = directory / "Song [abc123].mp3"
            expected.touch()
            self.assertEqual(_find_mp3_by_id("abc123", directory), expected)


if __name__ == "__main__":
    unittest.main()
