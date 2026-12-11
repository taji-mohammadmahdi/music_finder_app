from pathlib import Path
from typing import Any
from shazamio import Shazam


def read_field(obj: Any, name: str, default=None):
    """Read a field from a dict or an attribute-based object."""
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


async def recognize_file(audio_path: Path) -> dict | None:
    async with Shazam() as shazam:
        response = await shazam.recognize(str(audio_path))

    track = read_field(response, "track")
    if not track:
        return None

    images = read_field(track, "images", {}) or {}
    share = read_field(track, "share", {}) or {}
    return {
        "title": read_field(track, "title"),
        "artist": read_field(track, "subtitle"),
        "shazam_url": read_field(track, "url") or read_field(share, "href"),
        "cover_art_url": read_field(images, "coverart"),
    }
