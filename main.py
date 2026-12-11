import asyncio

from rich.console import Console

from src.config import MUSIC_DIR, RESULTS_DIR, SUPPORTED_EXTENSIONS
from src.downloader import download_audio
from src.recognizer import recognize_file
from src.youtube_search import search_youtube

console = Console()


async def process_file(audio_path):
    console.rule(f"[bold cyan]{audio_path.name}")
    console.print("[yellow]Identifying sample with Shazam...[/yellow]")
    track = await recognize_file(audio_path)

    if not track:
        console.print("[red]Shazam did not identify this sample.[/red]")
        return

    title = track.get("title") or "Unknown title"
    artist = track.get("artist") or "Unknown artist"
    console.print(f"[bold green]Recognized:[/bold green] {artist} — {title}")

    query = f"{artist} {title}".strip()
    console.print(f"[yellow]Searching YouTube:[/yellow] {query}")
    candidate = search_youtube(query)
    if not candidate:
        console.print("[red]No YouTube result found.[/red]")
        return

    console.print("\n[bold]YouTube candidate[/bold]")
    console.print(f"Title:   {candidate.get('title') or 'Unknown'}")
    console.print(f"Channel: {candidate.get('uploader') or candidate.get('channel') or 'Unknown'}")
    console.print(f"URL:     {candidate['url']}")

    answer = input("\nIs this the correct full track? [Y/n] ").strip().lower()
    if answer not in ("", "y", "yes"):
        console.print("[yellow]Skipped; nothing downloaded.[/yellow]")
        return

    console.print("\n[bold cyan]Downloading audio...[/bold cyan]")
    output = download_audio(candidate["url"])
    if output:
        console.print(f"[bold green]✓ Download complete:[/bold green] {output}")
    else:
        console.print("[red]Download finished, but output MP3 was not located.[/red]")


async def main():
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    audio_files = sorted(
        p for p in MUSIC_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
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
        except Exception as exc:
            console.print(f"[bold red]Error processing {path.name}:[/bold red] {exc}")

    console.print(f"\n[bold green]Finished.[/bold green] Full tracks are saved in: {RESULTS_DIR}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled by user.[/yellow]")
