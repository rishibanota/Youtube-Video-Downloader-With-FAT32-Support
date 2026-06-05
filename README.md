# YouTube Video Downloader with FAT32 Support

A Python script that downloads YouTube videos using `yt-dlp` and splits large downloads into FAT32-compatible segments using `ffmpeg`.

## Features

- Downloads videos using `yt-dlp`
- Automatically splits files larger than 3.2 GB to support FAT32 storage
- Uses `.env` configuration for easy customization
- Supports retrying downloads and continuing after failures

## Requirements

- Python 3.8 or newer
- `yt-dlp` (installed via pip)
- `python-dotenv` (installed via pip)
- `ffmpeg-python` (installed via pip)
- System `ffmpeg` binary installed and available in PATH

## Installation

1. Clone this repository:

```bash
git clone https://github.com/<your-username>/Youtube-Video-Downloader-With-FAT32-Support.git
cd Youtube-Video-Downloader-With-FAT32-Support
```

2. Install Python dependencies:

```bash
pip install -r requirements.txt
```

3. Install `ffmpeg` system binary:

- Windows: download from https://ffmpeg.org/download.html and add it to your PATH
- macOS: `brew install ffmpeg`
- Linux: `sudo apt install ffmpeg` or use your distribution package manager

## Configuration

Copy `.env.example` to `.env` and adjust values as needed.

Example `.env` values:

```env
FORMAT="720"
OUTPUT_PATH="."
CONTINUE="1"
LINKS_PATH="links.txt"
USE_COOKIES="0" # 1 to use cookies.txt from current folder if present, 0 to ignore
```

- `FORMAT`: Set the maximum video height (e.g. `720`, `1080`).
- `OUTPUT_PATH`: Output folder for downloaded videos.
- `CONTINUE`: `1` to continue downloading after a failed URL, `0` to stop.
- `LINKS_PATH`: Path to the text file containing YouTube URLs.

## Usage

1. Add YouTube URLs to `links.txt`, one URL per line.
2. Run the script:

```bash
python yt.py
```

3. The script will download each URL and remove it from `links.txt` after successful download.

## Notes

- This script uses `ffmpeg` for splitting when a downloaded file exceeds FAT32 size limits.
- The `ffmpeg-python` package is included for dependency management, but the script invokes the `ffmpeg` binary directly, so the system `ffmpeg` installation is still required.

## License

This repository is provided as-is for public use. Feel free to modify and redistribute.
