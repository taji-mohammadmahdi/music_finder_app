from yt_dlp import YoutubeDL


def search_youtube(query: str) -> dict | None:
    """Return the first YouTube search candidate without downloading it."""
    options = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": True,
        "noplaylist": True,
    }
    with YoutubeDL(options) as ydl:
        result = ydl.extract_info(f"ytsearch1:{query}", download=False)

    entries = (result or {}).get("entries") or []
    if not entries:
        return None

    item = entries[0]
    video_id = item.get("id")
    url = item.get("webpage_url")
    if not url and video_id:
        url = f"https://www.youtube.com/watch?v={video_id}"
    if not url and isinstance(item.get("url"), str):
        raw = item["url"]
        url = raw if raw.startswith("http") else f"https://www.youtube.com/watch?v={raw}"
    if not url:
        return None

    return {
        "id": video_id,
        "title": item.get("title"),
        "uploader": item.get("uploader"),
        "channel": item.get("channel"),
        "url": url,
    }
