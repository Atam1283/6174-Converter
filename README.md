6174-Converter

Flask ve yt-dlp tabanlı yerel web arayüzü üzerinden YouTube ve YouTube Music bağlantılarını MP3 (128 / 192 / 320 kbps) veya MP4 (best, 360p, 480p, 720p, 1080p) formatında indiren ve iş kuyruğunu canlı takip eden uygulama.

Not: Bu depo Atam1283/6174-Converter adıyla açılmış olup kaynak kod Flask + yt-dlp tabanlı bir YouTube medya indirici ve dönüştürücü sunucusudur.

İçindekiler

Türkçe Dokümantasyon

Özellikler

Proje Yapısı

Gereksinimler ve Bağımlılıklar

Kurulum ve Çalıştırma

Ortam Değişkenleri ve Ayarlar

API Uç Noktaları

English Documentation

Features

Project Structure

Requirements and Dependencies

Installation and Usage

Environment Variables and Configuration

API Endpoints

Türkçe Dokümantasyon

Özellikler

MP3 ve MP4 İndirme: YouTube (youtube.com, www.youtube.com, m.youtube.com, youtu.be) ve YouTube Music (music.youtube.com) bağlantıları için destek.

Kalite Seçenekleri:

MP3: 128, 192 (varsayılan) ve 320 kbps ses kalitesi.

MP4: best (varsayılan), 360, 480, 720 ve 1080 çözünürlük sınırları (FFmpeg varsa video + ses akışlarını birleştirir, yoksa tekil akış indirir).

Playlist Desteği: İsteğe bağlı oynatma listesi indirme (playlist parametresi).

Eşzamanlı İş Yöneticisi (JobManager): ThreadPoolExecutor ile varsayılan olarak aynı anda 2 indirme çalıştırır; bellekte en fazla 100 iş kaydı tutar.

İlerleme Takibi ve İptal: İndirme yüzdesi, hız, kalan süre (ETA), durum (queued, downloading, processing, complete, error, cancelled) ve görev iptali (cancel_event).

Geriye Dönük Uyumluluk: Yeni JSON /api/jobs uç noktalarının yanı sıra eski arayüz için /indir ve /progress rotalarını da barındırır.

Proje Yapısı

6174-Converter/
├── app.py                  # Flask uygulaması, JobManager ve yt-dlp entegrasyonu
├── ffmpeg.exe              # (İsteğe bağlı - Windows) Proje kökünde FFmpeg yürütülebilir dosyası
├── templates/
│   ├── index.html          # Ana web arayüzü şablonu
│   └── sonuc.html          # Sonuç / durum sayfası şablonu
└── static/
    └── favicon.ico         # Tarayıcı sekme simgesi


Gereksinimler ve Bağımlılıklar

Python: Python 3.9 veya üzeri önerilir.

Python Paketleri:

flask

yt-dlp

Harici Araç:

FFmpeg: MP3 ses dönüşümü ve ayrı video + ses MP4 birleştirmeleri için gereklidir. Uygulama önce proje kökündeki ffmpeg.exe dosyasını kontrol eder, bulamazsa sistem PATH değişkeninde ffmpeg arar.

Örnek requirements.txt içeriği:

flask>=3.0.0
yt-dlp>=2025.1.15


Kurulum ve Çalıştırma

Depoyu klonlayın ve dizine girin:

git clone https://github.com/Atam1283/6174-Converter.git
cd 6174-Converter


Sanal ortam oluşturun ve etkinleştirin:

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate


Python bağımlılıklarını yükleyin:

pip install flask yt-dlp


FFmpeg kurun (önerilen / MP3 için zorunlu):

Windows'ta ffmpeg.exe dosyasını proje kök dizinine koyun veya sistem PATH ortam değişkenine ekleyin.

Linux'ta sudo apt install ffmpeg (veya dağıtım paket yöneticiniz) ile kurun.

macOS'ta brew install ffmpeg komutunu çalıştırın.

Uygulamayı başlatın:

python app.py


Sunucu varsayılan olarak http://127.0.0.1:5000 adresinde çalışır.

Ortam Değişkenleri ve Ayarlar

Değişken / Sabit

Varsayılan Değer

Açıklama

DOWNLOAD_DIR (env)

~/Downloads

İndirilen dosyaların kaydedileceği hedef dizin.

MAX_WORKERS

2

Aynı anda çalışacak maksimum indirme iş parçacığı sayısı.

MAX_HISTORY

100

Bellekte tutulacak maksimum görev kaydı.

Sunucu adresi & portu

127.0.0.1:5000

app.run(...) ile yerel arayüzde yayınlanır (debug=False, threaded=True).

API Uç Noktaları

Web Sayfaları

GET / — index.html şablonunu döndürür.

GET /sonuc — sonuc.html şablonunu döndürür.

GET /favicon.ico — static/favicon.ico dosyasını sunar.

JSON İş API'si

POST /api/jobs — Yeni indirme görevi oluşturur (202 Accepted).

Desteklenen alanlar (JSON veya form):

url (zorunlu): YouTube veya YouTube Music URL'si.

format veya format_tipi: "mp3" veya "mp4" (varsayılan: "mp4").

quality: MP3 için "128", "192", "320" (varsayılan: "192"); MP4 için "best", "360", "480", "720", "1080" (varsayılan: "best").

playlist: "1", "true", "on", "yes" ile oynatma listesi modunu açar (varsayılan: tekil video).

GET /api/jobs — Tüm görevleri en yeniden eskiye sıralı JSON listesi olarak döndürür.

GET /api/jobs/<job_id> — Belirtilen görevin güncel durumunu döndürür.

POST /api/jobs/<job_id>/cancel — Devam eden veya sıradaki görevi iptal eder.

Eski Arayüz Rotaları

POST /indir — Form verisiyle görev başlatır ({"msg": "islem_basladi", "job_id": "..."}).

GET /progress — En son oluşturulan görevin yüzdesini, eşlenmiş durumunu (start, downloading, processing, complete, error, idle) ve hata bilgisini döndürür.

English Documentation

A Flask and yt-dlp web application that downloads YouTube and YouTube Music URLs as MP3 (128 / 192 / 320 kbps) or MP4 (best, 360p, 480p, 720p, 1080p) with real-time job tracking and cancellation support.

Note: This repository is hosted under Atam1283/6174-Converter; the source code implements a Flask + yt-dlp YouTube media downloader and converter service.

Features

MP3 & MP4 Downloads: Supports YouTube (youtube.com, www.youtube.com, m.youtube.com, youtu.be) and YouTube Music (music.youtube.com) URLs.

Quality Presets:

MP3: 128, 192 (default), and 320 kbps audio bitrate.

MP4: best (default), 360, 480, 720, and 1080 max height (merges separate video + audio streams when FFmpeg is available; falls back to single-stream formats otherwise).

Playlist Support: Optional playlist downloading via the playlist parameter.

Concurrent Job Manager (JobManager): Uses ThreadPoolExecutor with 2 concurrent workers by default and retains up to 100 jobs in memory.

Live Progress & Cancellation: Tracks percentage, speed, ETA, status (queued, downloading, processing, complete, error, cancelled), and supports cooperative cancellation via cancel_event.

Legacy Route Compatibility: Provides the JSON /api/jobs endpoints alongside /indir and /progress for older frontends.

Project Structure

6174-Converter/
├── app.py                  # Flask server, JobManager, and yt-dlp integration
├── ffmpeg.exe              # (Optional - Windows) FFmpeg binary in project root
├── templates/
│   ├── index.html          # Main web UI template
│   └── sonuc.html          # Result/status page template
└── static/
    └── favicon.ico         # Browser favicon


Requirements and Dependencies

Python: Python 3.9+ recommended.

Python Packages:

flask

yt-dlp

External Binary:

FFmpeg: Required for MP3 audio extraction and merging separate video and audio streams into MP4. The app checks for ffmpeg.exe in the project root first, then falls back to ffmpeg on the system PATH.

Sample requirements.txt:

flask>=3.0.0
yt-dlp>=2025.1.15


Installation and Usage

Clone the repository and enter the directory:

git clone https://github.com/Atam1283/6174-Converter.git
cd 6174-Converter


Create and activate a virtual environment:

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate


Install Python dependencies:

pip install flask yt-dlp


Install FFmpeg (recommended / required for MP3):

On Windows, place ffmpeg.exe in the project root or add ffmpeg to your system PATH.

On Linux, install via your package manager (e.g., sudo apt install ffmpeg).

On macOS, run brew install ffmpeg.

Start the server:

python app.py


By default, the app listens on http://127.0.0.1:5000.

Environment Variables and Configuration

Variable / Constant

Default

Description

DOWNLOAD_DIR (env)

~/Downloads

Target directory where downloaded files are saved.

MAX_WORKERS

2

Maximum number of concurrent download worker threads.

MAX_HISTORY

100

Maximum number of job records kept in memory.

Host & Port

127.0.0.1:5000

Served locally via app.run(...) (debug=False, threaded=True).

API Endpoints

Web Routes

GET / — Renders index.html.

GET /sonuc — Renders sonuc.html.

GET /favicon.ico — Serves static/favicon.ico.

JSON Job API

POST /api/jobs — Creates a new download job (202 Accepted).

Request fields (JSON or form):

url (required): YouTube or YouTube Music URL.

format or format_tipi: "mp3" or "mp4" (default: "mp4").

quality: "128", "192", or "320" for MP3 (default: "192"); "best", "360", "480", "720", or "1080" for MP4 (default: "best").

playlist: Enable playlist downloads with "1", "true", "on", or "yes" (default: single video).

GET /api/jobs — Returns all jobs ordered from newest to oldest.

GET /api/jobs/<job_id> — Returns details and progress for a specific job.

POST /api/jobs/<job_id>/cancel — Cancels a queued or active job.

Legacy Routes

POST /indir — Starts a job from form input ({"msg": "islem_basladi", "job_id": "..."}).

GET /progress — Returns progress percentage, legacy status (start, downloading, processing, complete, error, idle), and error message for the most recent job.
