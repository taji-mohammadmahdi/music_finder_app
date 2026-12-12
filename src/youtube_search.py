"""Backward-compatible helpers for the original YouTube-only search module."""

from src.music_search import search_music


def search_youtube(query: str) -> dict | None:
    """Return the best YouTube match for a free-text query."""
    candidates = search_music(title=query, artist="", max_candidates=8)
    return next((item for item in candidates if item.get("provider") == "YouTube"), None)
