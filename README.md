# Music Finder App

A standalone Python CLI that converts a short audio sample into a full-track audio file:

1. Put a short song clip in `music/`.
2. ShazamIO identifies the sample.
3. yt-dlp searches YouTube using the recognized artist and title.
4. The app displays the first candidate and asks you to confirm it.
5. The selected video's audio is extracted as a 192-kbps MP3 into `results/`.

The app does not download video. Use it only for content you have permission to download, and follow YouTube's terms and applicable copyright law. ShazamIO is an unofficial community client.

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
│   ├── youtube_search.py
│   ├── downloader.py
│   └── progress.py
└── tests/
    └── test_helpers.py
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
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Run the application

Put one or more samples in `music/`, for example `music/sample.mp3`, then run:

```bash
python main.py
```

The app processes supported files in alphabetical order. For each file, it identifies the song, searches YouTube, displays the first result, and asks whether it is the correct full track. Press Enter or type `y` to download; type `n` to skip.

Downloaded MP3 files are saved in `results/`. Original samples in `music/` are not modified or deleted.

Supported sample formats: MP3, M4A, AAC, WAV, FLAC, OGG, OPUS, MP4, WEBM.

Use a clear sample, ideally 10–20 seconds or longer. Very short, noisy, remixed, live, or heavily edited clips may not be recognized.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Troubleshooting

- **No Shazam match:** Try a longer, clearer sample. Recognition requires internet access.
- **Wrong YouTube result:** Answer `n` to skip it. The app never downloads without confirmation.
- **FFmpeg error:** Check `ffmpeg -version` in the same terminal.
- **No YouTube result:** Check connectivity and try again later; YouTube search and yt-dlp compatibility can change.

## GitHub setup

Create an empty repository on GitHub (do not initialize it with a README, license, or .gitignore). From this project folder:

```bash
git init
git branch -M main
git add .
git commit -m "feat: create standalone music recognition and download pipeline" \
  -m "Create a standalone CLI that scans local audio samples, identifies tracks through ShazamIO, searches YouTube for the recognized artist and title, asks for confirmation, and downloads the selected audio as an MP3 into results/.

- Add ShazamIO recognition with support for dictionary-based response payloads.
- Add YouTube candidate search through yt-dlp.
- Add a confirmation step to prevent downloading an incorrect search result.
- Add audio-only downloading and MP3 extraction through FFmpeg.
- Add Rich-based download progress reporting.
- Separate configuration, recognition, search, download, and progress logic into focused modules.
- Add requirements, documentation, Git ignore rules, and unit tests.
- Keep source samples in music/ and downloaded tracks in results/."

git remote add origin https://github.com/YOUR_USERNAME/music_finder_app.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username.

Use Conventional Commit prefixes (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`) for later changes. Write a concise title and a detailed body explaining what changed, why it changed, and its effect.
