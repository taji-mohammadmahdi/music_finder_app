import asyncio
import logging

from rich.console import Console
from rich.markup import escape

from src.config import (
    MAX_FALLBACK_SCORE_GAP,
    MIN_FALLBACK_SCORE,
    MUSIC_DIR,
    RESULTS_DIR,
    SUPPORTED_EXTENSIONS,
)
from src.downloader import download_audio
from src.music_search import search_music
from src.recognizer import recognize_file

console = Console()
logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")


def select_candidate(candidates: list[dict]) -> int | None:
    """Ask the user to confirm the only match or choose from ranked matches."""
    if not candidates:
        return None

    console.print("\n[bold]Ranked matches[/bold]")
    for index, candidate in enumerate(candidates, start=1):
        provider = escape(candidate.get("provider") or "Unknown source")
        title = escape(candidate.get("title") or "Unknown title")
        uploader = candidate.get("uploader") or candidate.get("channel") or "Unknown uploader"
        uploader = escape(str(uploader))
        score = candidate.get("score", 0)
        console.print(f"[bold cyan]{index}.[/] [{provider}] {title}")
        console.print(f"    Uploader: {uploader} | Match score: {score}/100")
        console.print(f"    {escape(candidate['url'])}")

    if len(candidates) == 1:
        answer = input("\nIs this the correct full track? [Y/n] ").strip().lower()
        return 0 if answer in ("", "y", "yes") else None

    while True:
        answer = input(f"\nSelect a match [1-{len(candidates)}, Enter=1, n=skip]: ").strip().lower()
        if answer in ("", "1"):
            return 0
        if answer in ("n", "no", "q", "quit"):
            return None
        if answer.isdigit() and 1 <= int(answer) <= len(candidates):
            return int(answer) - 1
        console.print("[yellow]Enter a listed number or n to skip.[/yellow]")


def _download_order(candidates: list[dict], selected_index: int) -> list[dict]:
    """Try the selected result first, then only close-scoring alternatives."""
    selected = candidates[selected_index]
    selected_score = int(selected.get("score", 0))
    fallback_floor = max(MIN_FALLBACK_SCORE, selected_score - MAX_FALLBACK_SCORE_GAP)

    ordered = [selected]
    for index, candidate in enumerate(candidates):
        if index == selected_index:
            continue
        if int(candidate.get("score", 0)) >= fallback_floor:
            ordered.append(candidate)
    return ordered


async def process_file(audio_path):
    console.rule(f"[bold cyan]{escape(audio_path.name)}")
    console.print("[yellow]Identifying sample with Shazam...[/yellow]")
    track = await recognize_file(audio_path)

    if not track:
        console.print("[red]Shazam did not identify this sample.[/red]")
        return

    title = track.get("title") or "Unknown title"
    artist = track.get("artist") or ""
    console.print(f"[bold green]Recognized:[/bold green] {escape(artist or 'Unknown artist')} — {escape(title)}")
    console.print("[yellow]Searching YouTube and SoundCloud...[/yellow]")

    candidates = search_music(title=title, artist=artist)
    if not candidates:
        console.print("[red]No suitable search results were found on YouTube or SoundCloud.[/red]")
        return

    selected_index = select_candidate(candidates)
    if selected_index is None:
        console.print("[yellow]Skipped; nothing downloaded.[/yellow]")
        return

    attempts = _download_order(candidates, selected_index)
    for attempt_index, candidate in enumerate(attempts):
        if attempt_index == 0:
            console.print(
                f"\n[bold cyan]Downloading selected result from {escape(candidate['provider'])}...[/bold cyan]"
            )
        else:
            console.print(
                f"[yellow]Previous download failed; trying close match from {escape(candidate['provider'])}...[/yellow]"
            )

        try:
            output = download_audio(candidate["url"])
        except Exception as exc:  # noqa: BLE001 - try a close-ranked fallback
            console.print(f"[red]Download attempt failed:[/red] {escape(str(exc))}")
            continue

        if output:
            console.print(f"[bold green]✓ Download complete:[/bold green] {output}")
            return

        console.print("[red]Download completed, but the MP3 output could not be located.[/red]")

    console.print("[bold red]All selected and close-match download attempts failed.[/bold red]")


async def main():
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    audio_files = sorted(
        path for path in MUSIC_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    console.print("\n[bold magenta]========== Music Finder App ==========[/bold magenta]")
    if not audio_files:
        console.print(f"[yellow]No supported audio files in {MUSIC_DIR}[/yellow]")
        console.print("Put a short audio sample in music/ and run again.")
        return

    console.print(f"Found {len(audio_files)} sample(s).")
    for path in audio_files:
        try:
            await process_file(path)
        except Exception as exc:  # noqa: BLE001 - keep batch processing alive
            console.print(f"[bold red]Error processing {escape(path.name)}:[/bold red] {escape(str(exc))}")

    console.print(f"\n[bold green]Finished.[/bold green] Full tracks are saved in: {RESULTS_DIR}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled by user.[/yellow]")
