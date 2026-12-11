# Music Finder App

A standalone Python CLI that identifies a short music sample and helps find the corresponding full track:

1. Put one or more samples in `music/`.
2. ShazamIO identifies the track title and artist.
3. The app builds two focused search queries while preserving version words such as `Slowed`, `Live`, and `Remix`.
4. yt-dlp searches YouTube and SoundCloud.
5. Results are deduplicated and ranked by title, artist, and version similarity.
6. Choose a result. If its download fails, the app may try only close-scoring alternatives.
7. Audio is extracted as a 192-kbps MP3 into `results/`.

The match score is a ranking heuristic, not a probability or a guarantee that a result is the exact recording. Ranking weighs title-token overlap (55%), artist-token overlap (25%), and version markers (20%). Always review the title/source before selecting it.

## Search providers

Automatic search currently uses yt-dlp's native `ytsearch` and `scsearch` extractors for YouTube and SoundCloud. A failure at one provider does not stop the other provider from being searched.

yt-dlp also supports direct URLs from additional sites, but support for downloading a direct URL is not the same as having a built-in search endpoint. Bandcamp, Audiomack, and Audius are therefore not advertised as automatic search providers in this version. They can be considered for later provider-specific integrations after their search mechanisms are implemented and tested.

## Requirements

- Python 3.11+
- Internet connection
- FFmpeg (required for MP3 extraction)
- macOS, Windows, or Linux

## Project structure

```text
music_finder_app/
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
├── music/
│   └── .gitkeep
├── results/
│   └── .gitkeep
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── recognizer.py
│   ├── music_search.py
│   ├── youtube_search.py       # compatibility wrapper for the original module
│   ├── downloader.py
│   └── progress.py
└── tests/
    ├── test_helpers.py
    └── test_music_search.py
```

## 1. Install FFmpeg

macOS with Homebrew:

```bash
brew install ffmpeg
ffmpeg -version
```

Windows: install FFmpeg and add it to PATH. Ubuntu/Debian:

```bash
sudo apt update
sudo apt install ffmpeg
```

## 2. Create the virtual environment

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

When yt-dlp extractors change upstream, update yt-dlp inside the active environment:

```bash
python -m pip install --upgrade yt-dlp
```

## 3. Run the application

Put one or more samples in `music/`, for example `music/sample.mp3`, then run:

```bash
python main.py
```

The app processes supported files in alphabetical order. Supported sample formats: MP3, M4A, AAC, WAV, FLAC, OGG, OPUS, MP4, and WEBM.

For one match, press Enter or type `y` to accept, or `n` to skip. When multiple matches are found, enter a result number; Enter selects the top-ranked result and `n` skips. After selection, if the download fails, the app tries only alternatives whose heuristic score is close to the selected result (at least 70/100 and no more than 15 points below the selected score).

Downloaded MP3 files are saved in `results/`. Original samples in `music/` are not modified or deleted. The app does not download video.

Use a clear sample, ideally 10–20 seconds or longer. Very short, noisy, remixed, live, or heavily edited clips may not be recognized. Some tracks are not publicly available on either search provider, and some pages may not be downloadable.

## Tests

The unit tests do not contact Shazam, YouTube, or SoundCloud. The search-provider orchestration is tested with a mocked yt-dlp client:

```bash
python -m unittest discover -s tests -v
```

## Troubleshooting

- **No Shazam match:** Try a longer, clearer sample. Recognition requires internet access.
- **No search results:** Check connectivity and update yt-dlp. Not every track is indexed by YouTube or SoundCloud.
- **Wrong result/version:** Skip it or select another candidate. Version words such as Slowed and Remix contribute to the ranking score but cannot prove audio identity.
- **Download failed:** The app attempts close-scoring alternatives. If all fail, the source may be unavailable, restricted, or temporarily unsupported.
- **FFmpeg error:** Check `ffmpeg -version` in the same terminal.

## Responsible use

Only download content that you own or have permission to download, and follow the relevant platform terms and applicable copyright law. ShazamIO is an unofficial community client.

## GitHub

For the next update, stage and commit the changed files with a descriptive message, then push:

```bash
git add .
git commit -m "feat: add ranked multi-source music search" \
  -m "Add YouTube and SoundCloud search, version-aware candidate scoring, deduplication, user selection, close-match download fallback, and isolated provider error handling. Add mocked tests and update documentation."
git push
```
