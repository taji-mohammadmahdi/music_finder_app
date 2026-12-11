from pathlib import Path

import yt_dlp
from rich.console import Console

from src.config import AUDIO_QUALITY, RESULTS_DIR
from src.progress import create_progress, create_progress_hook

console = Console()


def download_audio(url: str) -> Path | None:
    """Download best audio and extract a 192-kbps MP3 into results/."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    progress = create_progress(console)
    options = {
        "format": "bestaudio/best",
        "outtmpl": str(RESULTS_DIR / "%(title).180B [%(id)s].%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [create_progress_hook(progress)],
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": AUDIO_QUALITY,
        }],
    }

    with progress:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            prepared = Path(ydl.prepare_filename(info))
            output_path = prepared.with_suffix(".mp3")

    if output_path.exists():
        return output_path

    video_id = info.get("id")
    if video_id:
        matches = sorted(RESULTS_DIR.glob(f"*[{video_id}].mp3"))
        if matches:
            return matches[-1]
    return None
