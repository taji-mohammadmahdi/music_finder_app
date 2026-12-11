from pathlib import Path

from rich.console import Console

from src.config import AUDIO_QUALITY, RESULTS_DIR
from src.progress import create_progress, create_progress_hook

console = Console()


def _find_mp3_by_id(video_id: str) -> Path | None:
    """Find yt-dlp's postprocessed MP3 without glob metacharacter pitfalls."""
    marker = f"[{video_id}]"
    matches = [
        path for path in RESULTS_DIR.iterdir()
        if path.is_file() and path.suffix.lower() == ".mp3" and marker in path.stem
    ]
    return max(matches, key=lambda path: path.stat().st_mtime) if matches else None


def download_audio(url: str) -> Path | None:
    """Download best available audio and extract a 192-kbps MP3 into results/."""
    import yt_dlp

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
            if not isinstance(info, dict):
                return None
            prepared = Path(ydl.prepare_filename(info))
            output_path = prepared.with_suffix(".mp3")

    if output_path.exists():
        return output_path

    video_id = info.get("id")
    return _find_mp3_by_id(str(video_id)) if video_id else None
