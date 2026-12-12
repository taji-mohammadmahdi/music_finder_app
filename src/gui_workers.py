"""Background workers used by the PySide6 desktop interface."""

from __future__ import annotations

import asyncio
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from PySide6.QtCore import QThread, Signal

from src.download_plan import build_download_order
from src.downloader import download_audio
from src.music_search import search_music
from src.recognizer import recognize_file


MAX_COVER_BYTES = 8 * 1024 * 1024


def _download_cover(url: str | None) -> bytes:
    if not url:
        return b""
    request = Request(url, headers={"User-Agent": "MusicFinderApp/3.0"})
    try:
        with urlopen(request, timeout=12) as response:
            content_type = response.headers.get("Content-Type", "")
            if not content_type.lower().startswith("image/"):
                return b""
            data = response.read(MAX_COVER_BYTES + 1)
            return data if len(data) <= MAX_COVER_BYTES else b""
    except (OSError, URLError, TimeoutError, ValueError):
        return b""


class RecognitionWorker(QThread):
    stage_changed = Signal(str)
    succeeded = Signal(dict, list, bytes)
    failed = Signal(str)

    def __init__(self, audio_path: str, parent=None):
        super().__init__(parent)
        self.audio_path = Path(audio_path)

    def run(self) -> None:
        try:
            self.stage_changed.emit("در حال شناسایی قطعه با Shazam…")
            track = asyncio.run(recognize_file(self.audio_path))
            if not track:
                self.failed.emit("Shazam نتوانست این قطعه را شناسایی کند. یک نمونه واضح‌تر یا طولانی‌تر امتحان کن.")
                return

            title = track.get("title") or ""
            artist = track.get("artist") or ""
            self.stage_changed.emit("آهنگ شناسایی شد؛ در حال جست‌وجو در YouTube و SoundCloud…")
            candidates = search_music(title=title, artist=artist)
            self.stage_changed.emit("در حال دریافت تصویر کاور…")
            cover = _download_cover(track.get("cover_art_url"))
            self.succeeded.emit(track, candidates, cover)
        except Exception as exc:  # noqa: BLE001 - surface provider errors to the UI
            self.failed.emit(f"فرآیند شناسایی با خطا متوقف شد: {exc}")


class DownloadWorker(QThread):
    stage_changed = Signal(str)
    attempt_started = Signal()
    progress_changed = Signal(dict)
    succeeded = Signal(str, dict)
    failed = Signal(str)

    def __init__(self, candidates: list[dict], selected_index: int, output_dir: str, parent=None):
        super().__init__(parent)
        self.candidates = candidates
        self.selected_index = selected_index
        self.output_dir = Path(output_dir)

    def run(self) -> None:
        attempts = build_download_order(self.candidates, self.selected_index)
        errors: list[str] = []

        for index, candidate in enumerate(attempts):
            self.attempt_started.emit()
            provider = candidate.get("provider") or "منبع ناشناس"
            title = candidate.get("title") or "آهنگ انتخاب‌شده"
            if index == 0:
                self.stage_changed.emit(f"در حال دانلود از {provider}: {title}")
            else:
                self.stage_changed.emit(f"دانلود نتیجه قبلی ناموفق بود؛ تلاش با نتیجه نزدیک از {provider}…")

            try:
                output = download_audio(
                    candidate["url"],
                    output_dir=self.output_dir,
                    progress_callback=self.progress_changed.emit,
                )
            except Exception as exc:  # noqa: BLE001 - try only close-ranked alternatives
                errors.append(f"{provider} — {title}: {exc}")
                continue

            if output:
                self.succeeded.emit(str(output), candidate)
                return
            errors.append(f"{provider} — {title}: فایل MP3 خروجی پیدا نشد.")

        details = "\n".join(errors) if errors else "هیچ نتیجه قابل دانلودی پیدا نشد."
        self.failed.emit(f"دانلود ناموفق بود.\n{details}")
