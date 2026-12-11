from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MUSIC_DIR = PROJECT_ROOT / "music"
RESULTS_DIR = PROJECT_ROOT / "results"
SUPPORTED_EXTENSIONS = {
    ".mp3", ".m4a", ".aac", ".wav", ".flac",
    ".ogg", ".opus", ".mp4", ".webm",
}
AUDIO_QUALITY = "192"

# Search limits keep fallback discovery useful without making each sample
# issue an excessive number of network requests.
SEARCH_RESULTS_PER_QUERY = 5
MAX_CANDIDATES = 8
MIN_FALLBACK_SCORE = 70
MAX_FALLBACK_SCORE_GAP = 15
