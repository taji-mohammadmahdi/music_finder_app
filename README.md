# Music Finder App

Music Finder App identifies a short music sample, finds likely full-track matches, and downloads the selected audio as a 192-kbps MP3.

Version 3 adds a PySide6 desktop GUI while keeping the original command-line workflow available.

## Desktop GUI workflow

1. Click **Select audio file** and choose a supported sample from anywhere on your computer. The file does not need to be copied into `music/`.
2. ShazamIO identifies the track. The GUI displays its title, artist, available metadata, cover art, and Shazam page.
3. The app searches YouTube and SoundCloud, then shows ranked candidate results. The ranking is a heuristic, not a probability or a guarantee that a result is the exact recording.
4. Select the candidate you want and click **Download selected result**.
5. Confirm the download. The app then asks where to save the MP3.
6. Download progress, speed, and ETA are displayed in the window. The finished MP3 is saved directly to the folder you selected.

The original sample is never moved, modified, or deleted. If the chosen download fails, the app may try only close-scoring alternatives. Those fallback attempts use the same destination folder.

## Search providers and matching

Automatic search uses yt-dlp's native YouTube (`ytsearch`) and SoundCloud (`scsearch`) extractors. A failure at one provider does not stop the other provider from being searched.

Search preserves version words such as `Slowed`, `Live`, `Remix`, `Acoustic`, and `Instrumental`. Candidate ranking weighs title-token overlap (55%), artist-token overlap (25%), and version markers (20%). Always review the title and source before downloading.

Direct URL support in yt-dlp does not mean every site has a built-in search endpoint. Bandcamp, Audiomack, and Audius are not advertised as automatic search providers in this version.

## Project structure

```text
music_finder_app/
├── gui.py                       # Desktop GUI entry point
├── main.py                      # Original CLI entry point
├── requirements.txt
├── requirements-build.txt
├── README.md
├── .gitignore
├── music/                       # Optional CLI sample folder
├── results/                     # Original CLI output folder
├── scripts/
│   ├── build_windows.bat        # Creates a Windows one-file EXE
│   └── build_macos.sh           # Creates a macOS app bundle
├── src/
│   ├── config.py
│   ├── recognizer.py
│   ├── music_search.py
│   ├── youtube_search.py
│   ├── downloader.py
│   ├── download_plan.py
│   ├── gui_app.py
│   ├── gui_workers.py
│   └── progress.py
└── tests/
```

The GUI runs recognition, search, artwork retrieval, and downloading in background `QThread` workers so network operations do not freeze the window. The downloader accepts an explicit output directory; the CLI continues to use `results/` by default.

## Requirements

- Python 3.11 or newer
- Internet connection
- FFmpeg (required for audio extraction)
- macOS, Windows, or Linux

## Install FFmpeg

macOS with Homebrew:

```bash
brew install ffmpeg
ffmpeg -version
```

Windows: install FFmpeg and add `ffmpeg.exe` to PATH. For a packaged Windows executable, the build script locates FFmpeg and bundles it into the executable.

Ubuntu/Debian:

```bash
sudo apt update
sudo apt install ffmpeg
```

## Create the virtual environment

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

When yt-dlp extractors change upstream, update yt-dlp in the active environment:

```bash
python -m pip install --upgrade yt-dlp
```

## Run the desktop GUI

```bash
python gui.py
```

## Run the original CLI

Put one or more samples in `music/`, then run:

```bash
python main.py
```

Supported sample formats: MP3, M4A, AAC, WAV, FLAC, OGG, OPUS, MP4, and WEBM. The CLI processes supported files in alphabetical order and saves MP3 files in `results/`.

## Build a Windows EXE

A real Windows executable must be built on Windows; PyInstaller does not cross-compile a Windows EXE from macOS.

On a Windows machine, open PowerShell in the project folder and install the normal requirements first:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Then ensure FFmpeg is installed and available through PATH, and run:

```powershell
scripts\build_windows.bat
```

The output is `dist/MusicFinderApp.exe`. The script includes the detected `ffmpeg.exe` and `ffprobe.exe` in the packaged application.

## Build a macOS app

```bash
chmod +x scripts/build_macos.sh
./scripts/build_macos.sh
```

The app bundle is created under `dist/`.

## Tests

The unit tests do not contact Shazam, YouTube, or SoundCloud:

```bash
python -m unittest discover -s tests -v
```

## Troubleshooting

- **No Shazam match:** Try a longer, clearer sample. Recognition requires internet access.
- **No search results:** Check connectivity and update yt-dlp. Not every track is indexed by YouTube or SoundCloud.
- **Wrong result/version:** Select another candidate. Version words contribute to ranking but cannot prove audio identity.
- **Download failed:** The app may try close-scoring alternatives. If all attempts fail, the source may be unavailable, restricted, or temporarily unsupported.
- **FFmpeg error:** Check `ffmpeg -version` in the same terminal. Rebuild the packaged application after changing the FFmpeg binary.
- **GUI package missing:** Confirm that the active virtual environment has been activated and run `python -m pip install -r requirements.txt`.

## Responsible use

Only download content that you own or have permission to download, and follow the relevant platform terms and applicable copyright law. ShazamIO is an unofficial community client.

## Git workflow

Keep GUI development isolated from `main`. Stage and commit changes on the GUI feature branch, then push it for review:

```bash
git add .
git commit -m "feat(gui): add desktop music recognition and download workflow" \
  -m "Add a PySide6 desktop interface with file selection, Shazam track details and cover art, ranked YouTube/SoundCloud results, explicit download confirmation, destination-folder selection, and background progress reporting. Extend the downloader to save to a user-selected directory while preserving the original CLI output behavior. Add PyInstaller build scripts for Windows and macOS."
git push
```
