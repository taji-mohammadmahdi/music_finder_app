from pathlib import Path
import sys

from rich.console import Console

from src.config import AUDIO_QUALITY, RESULTS_DIR
from src.progress import create_progress, create_progress_hook

console = Console()


def _find_mp3_by_id(video_id: str, output_dir: Path | None = None) -> Path | None:
    """Find yt-dlp's postprocessed MP3 without glob metacharacter pitfalls."""
    directory = Path(output_dir) if output_dir is not None else RESULTS_DIR
    if not directory.exists():
        return None
    marker = f"[{video_id}]"
    matches = [
        path for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() == ".mp3" and marker in path.stem
    ]
    return max(matches, key=lambda path: path.stat().st_mtime) if matches else None


def _bundled_ffmpeg_location() -> str | None:
    """Return the bundled FFmpeg binary path when running a PyInstaller build."""
    if not getattr(sys, "frozen", False):
        return None

    bundle_root = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    executable_name = "ffmpeg.exe" if sys.platform.startswith("win") else "ffmpeg"
    probe_name = "ffprobe.exe" if sys.platform.startswith("win") else "ffprobe"
    executable = bundle_root / executable_name
    probe = bundle_root / probe_name
    return str(bundle_root) if executable.is_file() and probe.is_file() else None


def _callback_progress_hook(callback):
    def hook(data: dict) -> None:
        status = data.get("status")
        downloaded = int(data.get("downloaded_bytes") or 0)
        total = data.get("total_bytes") or data.get("total_bytes_estimate")
        percent = round(downloaded * 100 / total, 1) if total else None
        callback({
            "status": status,
            "percent": percent,
            "downloaded_bytes": downloaded,
            "total_bytes": int(total) if total else None,
            "speed": data.get("speed"),
            "eta": data.get("eta"),
            "filename": data.get("filename") or "",
        })
    return hook


def download_audio(
    url: str,
    output_dir: Path | str | None = None,
    progress_callback=None,
) -> Path | None:
    """Download best audio and extract a 192-kbps MP3 into ``output_dir``.

    When no output directory is passed, the original CLI behavior is kept and
    files are written to the project's results/ directory.
    """
    import yt_dlp

    destination = Path(output_dir) if output_dir is not None else RESULTS_DIR
    destination = destination.expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)

    options = {
        "format": "bestaudio/best",
        "outtmpl": str(destination / "%(title).180B [%(id)s].%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": AUDIO_QUALITY,
        }],
    }

    ffmpeg_location = _bundled_ffmpeg_location()
    if ffmpeg_location:
        options["ffmpeg_location"] = ffmpeg_location

    if progress_callback is not None:
        options["progress_hooks"] = [_callback_progress_hook(progress_callback)]
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            if not isinstance(info, dict):
                return None
            prepared = Path(ydl.prepare_filename(info))
            output_path = prepared.with_suffix(".mp3")
    else:
        progress = create_progress(console)
        options["progress_hooks"] = [create_progress_hook(progress)]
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
    return _find_mp3_by_id(str(video_id), destination) if video_id else None
