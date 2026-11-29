# 6174-Converter

Web-based YouTube & YouTube Music downloader and converter built with Flask and `yt-dlp`.  
Flask ve `yt-dlp` ile geliştirilmiş web tabanlı YouTube ve YouTube Music indirici ve dönüştürücü.

---

## English

### Overview
**6174-Converter** lets you download YouTube and YouTube Music links as **MP3** or **MP4** through a local web interface with live progress tracking and job cancellation.

### Features
- **Formats:** MP3 (`128`, `192`, `320` kbps) and MP4 (`best`, `360p`, `480p`, `720p`, `1080p`).
- **Playlists:** Download single videos or full playlists.
- **Queue & Progress:** Runs up to 2 concurrent downloads and tracks percentage, speed, and ETA.
- **Cancellation:** Cancel queued or active jobs anytime.

### Requirements
- Python 3.9+
- Dependencies (`requirements.txt`): `flask`, `yt-dlp`, `imageio-ffmpeg`, `gunicorn`
- **FFmpeg:** Required for MP3 conversion and merging separate video and audio streams into MP4.

### Installation & Run
```bash
git clone https://github.com/Atam1283/6174-Converter.git
cd 6174-Converter
pip install -r requirements.txt
python app.py
