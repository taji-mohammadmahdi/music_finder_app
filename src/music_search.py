"""Multi-source music search using yt-dlp's native search extractors.

Automatic search providers:
- YouTube: ytsearch
- SoundCloud: scsearch

The returned URLs are handed to the same yt-dlp downloader regardless of
which provider produced them.
"""

from __future__ import annotations

import logging
import unicodedata
from typing import Any

from src.config import MAX_CANDIDATES, SEARCH_RESULTS_PER_QUERY

LOGGER = logging.getLogger(__name__)

SEARCH_PROVIDERS = (
    ("YouTube", "ytsearch"),
    ("SoundCloud", "scsearch"),
)

# These modifiers are deliberately kept in search queries and considered
# during ranking. A Slowed result should not silently be treated as the
# original version, for example.
VERSION_MARKERS = (
    "radio edit",
    "sped up",
    "speed up",
    "nightcore",
    "instrumental",
    "acoustic",
    "extended",
    "remastered",
    "remaster",
    "slowed",
    "remix",
    "reverb",
    "live",
    "cover",
    "karaoke",
    "demo",
    "edit",
)


def normalize_text(value: Any) -> str:
    """Normalize punctuation/case while preserving non-Latin letters."""
    text = unicodedata.normalize("NFKC", str(value or "")).casefold()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join("".join(char if char.isalnum() else " " for char in text).split())


def _tokens(value: Any) -> set[str]:
    return set(normalize_text(value).split())


def _token_coverage(expected: Any, actual: Any) -> float:
    expected_tokens = _tokens(expected)
    if not expected_tokens:
        return 0.0
    return len(expected_tokens.intersection(_tokens(actual))) / len(expected_tokens)


def build_search_queries(title: str, artist: str) -> list[str]:
    """Build a small set of complementary queries without dropping versions."""
    clean_title = normalize_text(title)
    clean_artist = normalize_text(artist)
    if not clean_title:
        return []

    queries = []
    if clean_artist:
        queries.extend((f"{clean_artist} {clean_title}", f"{clean_title} {clean_artist}"))
    else:
        queries.append(clean_title)

    unique: list[str] = []
    seen: set[str] = set()
    for query in queries:
        key = normalize_text(query)
        if key and key not in seen:
            seen.add(key)
            unique.append(query)
    return unique


def _version_markers(value: Any) -> set[str]:
    normalized = f" {normalize_text(value)} "
    return {
        marker for marker in VERSION_MARKERS
        if f" {marker} " in normalized
    }


def score_candidate(title: str, artist: str, candidate: dict) -> int:
    """Return a deterministic 0-100 ranking score (not a probability)."""
    candidate_title = candidate.get("title") or ""
    title_score = _token_coverage(title, candidate_title)

    artist_metadata = " ".join(
        str(candidate.get(field) or "")
        for field in ("artist", "uploader", "channel", "creator", "title")
    )
    artist_score = _token_coverage(artist, artist_metadata) if normalize_text(artist) else 1.0

    expected_versions = _version_markers(title)
    actual_versions = _version_markers(candidate_title)
    if expected_versions:
        missing_versions = expected_versions - actual_versions
        extra_versions = actual_versions - expected_versions
        if missing_versions:
            version_score = 0.05
        elif extra_versions:
            version_score = 0.15
        else:
            version_score = 1.0
    else:
        # Avoid ranking a remix/live/slowed version above an unmodified track
        # when Shazam did not identify one of those variants.
        version_score = 0.15 if actual_versions else 1.0

    score = 0.55 * title_score + 0.25 * artist_score + 0.20 * version_score
    return round(score * 100)


def _candidate_url(item: dict, provider: str) -> str | None:
    """Resolve a search entry to a page URL, not a transient media URL."""
    for field in ("webpage_url", "original_url"):
        value = item.get(field)
        if isinstance(value, str) and value.startswith(("https://", "http://")):
            return value

    raw_url = item.get("url")
    if isinstance(raw_url, str) and raw_url.startswith(("https://", "http://")):
        return raw_url

    if provider == "YouTube" and item.get("id"):
        return f"https://www.youtube.com/watch?v={item['id']}"

    return None


def _make_candidate(item: dict, provider: str) -> dict | None:
    url = _candidate_url(item, provider)
    if not url:
        return None

    title = item.get("title") or item.get("fulltitle")
    if not title:
        return None

    return {
        "provider": provider,
        "id": item.get("id"),
        "title": str(title),
        "artist": item.get("artist"),
        "uploader": item.get("uploader"),
        "channel": item.get("channel"),
        "url": url,
    }


def rank_candidates(title: str, artist: str, candidates: list[dict]) -> list[dict]:
    """Score, deduplicate by page URL, and sort candidates best-first."""
    unique: dict[str, dict] = {}
    for candidate in candidates:
        url = candidate.get("url")
        if not isinstance(url, str) or not url.startswith(("https://", "http://")):
            continue
        scored = dict(candidate)
        scored["score"] = score_candidate(title, artist, scored)
        current = unique.get(url)
        if current is None or scored["score"] > current["score"]:
            unique[url] = scored

    provider_order = {name: index for index, (name, _prefix) in enumerate(SEARCH_PROVIDERS)}
    return sorted(
        unique.values(),
        key=lambda item: (-item["score"], provider_order.get(item.get("provider"), 99)),
    )


def search_music(
    title: str,
    artist: str,
    results_per_query: int = SEARCH_RESULTS_PER_QUERY,
    max_candidates: int = MAX_CANDIDATES,
) -> list[dict]:
    """Search YouTube and SoundCloud, then return ranked, deduplicated results.

    Provider/query failures are isolated: one unavailable source does not
    prevent results from another source from being returned.
    """
    queries = build_search_queries(title, artist)
    if not queries:
        return []

    if results_per_query < 1 or max_candidates < 1:
        raise ValueError("Search result limits must be positive integers.")

    # Lazy import keeps scoring/query tests independent of yt-dlp and makes
    # provider construction straightforward to mock.
    from yt_dlp import YoutubeDL

    options = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": True,
        # Search extractors return playlists of matches; do not collapse them
        # to a single entry with noplaylist=True.
        "ignoreerrors": True,
        "socket_timeout": 15,
        "retries": 1,
        "extractor_retries": 1,
    }

    candidates: list[dict] = []
    with YoutubeDL(options) as ydl:
        for provider, prefix in SEARCH_PROVIDERS:
            for query in queries:
                search_term = f"{prefix}{results_per_query}:{query}"
                try:
                    result = ydl.extract_info(search_term, download=False) or {}
                except Exception as exc:  # noqa: BLE001 - provider failures are recoverable
                    LOGGER.warning("%s search failed for %r: %s", provider, query, exc)
                    continue

                entries = result.get("entries") or []
                for item in entries:
                    if not isinstance(item, dict):
                        continue
                    candidate = _make_candidate(item, provider)
                    if candidate:
                        candidates.append(candidate)

    return rank_candidates(title, artist, candidates)[:max_candidates]
