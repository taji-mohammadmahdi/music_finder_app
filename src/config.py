from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MUSIC_DIR = PROJECT_ROOT / "music"
RESULTS_DIR = PROJECT_ROOT / "results"
SUPPORTED_EXTENSIONS = {
    ".mp3", ".m4a", ".aac", ".wav", ".flac",
    ".ogg", ".opus", ".mp4", ".webm",
}
AUDIO_QUALITY = "192"
