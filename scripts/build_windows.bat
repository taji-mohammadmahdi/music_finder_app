@echo off
setlocal
cd /d "%~dp0\.."

echo [1/4] Checking Python...
python --version
if errorlevel 1 (
    echo Python was not found. Install Python 3.11 or newer and add it to PATH.
    exit /b 1
)

echo [2/4] Finding FFmpeg...
set "FFMPEG_EXE="
set "FFPROBE_EXE="
for /f "delims=" %%F in ('where ffmpeg 2^>nul') do (
    set "FFMPEG_EXE=%%F"
    goto :ffmpeg_found
)
:ffmpeg_found
for /f "delims=" %%F in ('where ffprobe 2^>nul') do (
    set "FFPROBE_EXE=%%F"
    goto :ffprobe_found
)
:ffprobe_found
if "%FFMPEG_EXE%"=="" if exist "vendor\ffmpeg\ffmpeg.exe" set "FFMPEG_EXE=%CD%\vendor\ffmpeg\ffmpeg.exe"
if "%FFPROBE_EXE%"=="" if exist "vendor\ffmpeg\ffprobe.exe" set "FFPROBE_EXE=%CD%\vendor\ffmpeg\ffprobe.exe"
if "%FFMPEG_EXE%"=="" (
    echo ffmpeg.exe was not found.
    exit /b 1
)
if "%FFPROBE_EXE%"=="" (
    echo ffprobe.exe was not found. Install the full FFmpeg package or place it in vendor\ffmpeg.
    exit /b 1
)
echo Using FFmpeg: %FFMPEG_EXE%
echo Using FFprobe: %FFPROBE_EXE%

echo [3/4] Installing build dependencies...
python -m pip install --upgrade pip
if errorlevel 1 exit /b 1
python -m pip install -r requirements-build.txt
if errorlevel 1 exit /b 1

echo [4/4] Building MusicFinderApp.exe...
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "MusicFinderApp" --collect-all shazamio --collect-all yt_dlp --collect-all certifi --add-binary "%FFMPEG_EXE%;." --add-binary "%FFPROBE_EXE%;." gui.py
if errorlevel 1 exit /b 1

echo.
echo Build complete: dist\MusicFinderApp.exe
echo FFmpeg and FFprobe have been bundled into the executable.
endlocal
