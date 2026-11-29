import os
import re
import shutil
import logging
import threading
import time
import uuid
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from urllib.parse import urlparse

from flask import Flask, render_template, request, jsonify, send_from_directory
import yt_dlp
from yt_dlp.utils import DownloadError

# ---------------------------------------------------------------------------
# Ayarlar
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.environ.get(
    "DOWNLOAD_DIR", os.path.join(os.path.expanduser("~"), "Downloads")
)
MAX_WORKERS = 2          # Aynı anda çalışacak indirme sayısı
MAX_HISTORY = 100        # Bellekte tutulacak en fazla iş kaydı
FINAL_STATES = {"complete", "error", "cancelled"}

ALLOWED_HOSTS = {
    "youtube.com", "www.youtube.com", "m.youtube.com",
    "music.youtube.com", "youtu.be",
}
VIDEO_QUALITIES = {"best", "360", "480", "720", "1080"}
AUDIO_QUALITIES = {"128", "192", "320"}

ANSI_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("yt-indirici")

app = Flask(__name__)
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
def clean_ansi(value) -> str:
    return ANSI_RE.sub("", str(value or "")).strip()


def parse_percent(value):
    try:
        return float(clean_ansi(value).rstrip("%"))
    except ValueError:
        return None


def find_ffmpeg():
    """FFmpeg'in dizinini döndürür; bulunamazsa None."""
    if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")):
        return BASE_DIR
    found = shutil.which("ffmpeg")
    return os.path.dirname(found) if found else None


def is_youtube_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    host = (parsed.hostname or "").lower()
    return parsed.scheme in ("http", "https") and host in ALLOWED_HOSTS


def parse_request(src):
    """Form veya JSON verisini doğrular. (params, hata) döndürür."""
    url = (src.get("url") or "").strip()
    fmt = (src.get("format") or src.get("format_tipi") or "mp4").lower()
    if fmt not in ("mp3", "mp4"):
        return None, "Geçersiz format. 'mp3' veya 'mp4' olmalı."

    default_quality = "192" if fmt == "mp3" else "best"
    quality = str(src.get("quality") or default_quality)
    allowed = AUDIO_QUALITIES if fmt == "mp3" else VIDEO_QUALITIES
    if quality not in allowed:
        return None, f"Geçersiz kalite: {quality}"

    if not is_youtube_url(url):
        return None, "Geçerli bir YouTube bağlantısı girin."

    playlist = str(src.get("playlist", "0")).lower() in ("1", "true", "on", "yes")
    return {"url": url, "fmt": fmt, "quality": quality, "playlist": playlist}, None


# ---------------------------------------------------------------------------
# İş (job) modeli
# ---------------------------------------------------------------------------
class DownloadCancelled(Exception):
    """Kullanıcı iptal ettiğinde yt-dlp hook'undan fırlatılır."""


@dataclass
class Job:
    url: str
    fmt: str
    quality: str
    playlist: bool
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    status: str = "queued"      # queued, downloading, processing, complete, error, cancelled
    percent: float = 0.0
    speed: str = ""
    eta: str = ""
    title: str = ""
    filename: str = ""
    error: str = ""
    created: float = field(default_factory=time.time)
    cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)

    def to_dict(self):
        return {
            "id": self.id,
            "url": self.url,
            "format": self.fmt,
            "quality": self.quality,
            "status": self.status,
            "percent": round(self.percent, 1),
            "percent_str": f"{self.percent:.1f}%",
            "speed": self.speed,
            "eta": self.eta,
            "title": self.title,
            "filename": self.filename,
            "error": self.error,
        }


# ---------------------------------------------------------------------------
# yt-dlp hook'ları ve indirme mantığı
# ---------------------------------------------------------------------------
def on_progress(job: Job, d: dict):
    if job.cancel_event.is_set():
        raise DownloadCancelled()

    status = d.get("status")
    if status == "downloading":
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        done = d.get("downloaded_bytes") or 0
        if total:
            job.percent = min(done * 100.0 / total, 99.9)
        else:
            job.percent = parse_percent(d.get("_percent_str")) or job.percent
        job.speed = clean_ansi(d.get("_speed_str"))
        job.eta = clean_ansi(d.get("_eta_str"))
        job.status = "downloading"
        if not job.title:
            job.title = (d.get("info_dict") or {}).get("title", "")


def on_postprocess(job: Job, d: dict):
    if job.cancel_event.is_set():
        raise DownloadCancelled()
    if d.get("status") == "started":
        job.status = "processing"


def build_ydl_opts(job: Job, ffmpeg_loc):
    height = "" if job.quality == "best" else f"[height<={job.quality}]"

    opts = {
        "outtmpl": os.path.join(DOWNLOAD_DIR, "%(title)s [%(id)s].%(ext)s"),
        "trim_file_name": 120,
        "noplaylist": not job.playlist,
        "progress_hooks": [lambda d: on_progress(job, d)],
        "postprocessor_hooks": [lambda d: on_postprocess(job, d)],
        "extractor_args": {"youtube": {"player_client": ["android", "web"]}},
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "retries": 5,
        "fragment_retries": 5,
        "concurrent_fragment_downloads": 4,
    }
    if ffmpeg_loc:
        opts["ffmpeg_location"] = ffmpeg_loc

    if job.fmt == "mp3":
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": job.quality,
        }]
    elif ffmpeg_loc:
        # Ayrı video + ses akışlarını birleştirerek en yüksek kaliteyi al
        opts["format"] = (
            f"bestvideo{height}[ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo{height}+bestaudio/best{height}"
        )
        opts["merge_output_format"] = "mp4"
    else:
        # FFmpeg yoksa birleştirme gerektirmeyen tekil format kullan
        opts["format"] = f"best{height}[ext=mp4]/best{height}"

    return opts


def run_job(job: Job):
    if job.cancel_event.is_set():
        job.status = "cancelled"
        return

    ffmpeg_loc = find_ffmpeg()
    if job.fmt == "mp3" and not ffmpeg_loc:
        job.status = "error"
        job.error = ("MP3 dönüştürme için FFmpeg gerekli. ffmpeg.exe dosyasını "
                     "proje klasörüne koyun veya PATH'e ekleyin.")
        return

    job.status = "downloading"
    try:
        with yt_dlp.YoutubeDL(build_ydl_opts(job, ffmpeg_loc)) as ydl:
            info = ydl.extract_info(job.url, download=True)
            if not info:
                raise DownloadError("Video bilgisi alınamadı.")

            job.title = info.get("title") or job.title
            if "entries" not in info:  # tekil video
                path = ydl.prepare_filename(info)
                if job.fmt == "mp3":
                    path = os.path.splitext(path)[0] + ".mp3"
                job.filename = os.path.basename(path)

        job.percent = 100.0
        job.status = "complete"
        logger.info("Tamamlandı: %s (%s)", job.title, job.id)

    except DownloadCancelled:
        job.status = "cancelled"
    except DownloadError as e:
        if job.cancel_event.is_set():
            job.status = "cancelled"
        else:
            job.status = "error"
            job.error = clean_ansi(e)
            logger.warning("İndirme hatası (%s): %s", job.id, job.error)
    except Exception:
        if job.cancel_event.is_set():
            job.status = "cancelled"
        else:
            logger.exception("Beklenmeyen hata (%s)", job.id)
            job.status = "error"
            job.error = "Beklenmeyen bir hata oluştu. Konsol günlüğüne bakın."


# ---------------------------------------------------------------------------
# İş yöneticisi (thread-safe)
# ---------------------------------------------------------------------------
class JobManager:
    def __init__(self):
        self._jobs: OrderedDict[str, Job] = OrderedDict()
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=MAX_WORKERS, thread_name_prefix="dl")

    def create(self, **params) -> Job:
        job = Job(**params)
        with self._lock:
            self._jobs[job.id] = job
            self._prune()
        self._pool.submit(run_job, job)
        return job

    def get(self, job_id: str):
        with self._lock:
            return self._jobs.get(job_id)

    def latest(self):
        with self._lock:
            return next(reversed(self._jobs.values()), None) if self._jobs else None

    def all(self):
        with self._lock:
            return [j.to_dict() for j in reversed(self._jobs.values())]

    def cancel(self, job_id: str):
        job = self.get(job_id)
        if job is None:
            return None, "Görev bulunamadı."
        if job.status in FINAL_STATES:
            return job, "Görev zaten tamamlanmış."
        job.cancel_event.set()
        return job, None

    def _prune(self):
        """Eski tamamlanmış kayıtları temizle."""
        finished = [jid for jid, j in self._jobs.items() if j.status in FINAL_STATES]
        while len(self._jobs) > MAX_HISTORY and finished:
            self._jobs.pop(finished.pop(0), None)


jobs = JobManager()

# Eski arayüz için durum eşlemesi
LEGACY_STATUS = {
    "queued": "start",
    "downloading": "downloading",
    "processing": "processing",
    "complete": "complete",
    "error": "error",
    "cancelled": "error",
}


# ---------------------------------------------------------------------------
# Web rotaları
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/sonuc")
def sonuc():
    return render_template("sonuc.html")


@app.route("/favicon.ico")
def favicon():
    return send_from_directory(os.path.join(app.root_path, "static"),
                               "favicon.ico", mimetype="image/x-icon")


# --- Yeni JSON API ---------------------------------------------------------
@app.post("/api/jobs")
def api_create_job():
    params, error = parse_request(request.get_json(silent=True) or request.form)
    if error:
        return jsonify({"error": error}), 400
    job = jobs.create(**params)
    return jsonify(job.to_dict()), 202


@app.get("/api/jobs")
def api_list_jobs():
    return jsonify(jobs.all())


@app.get("/api/jobs/<job_id>")
def api_get_job(job_id):
    job = jobs.get(job_id)
    if job is None:
        return jsonify({"error": "Görev bulunamadı."}), 404
    return jsonify(job.to_dict())


@app.post("/api/jobs/<job_id>/cancel")
def api_cancel_job(job_id):
    job, error = jobs.cancel(job_id)
    if job is None:
        return jsonify({"error": error}), 404
    if error:
        return jsonify({"error": error, "job": job.to_dict()}), 409
    return jsonify(job.to_dict())


# --- Eski arayüz uyumluluğu ------------------------------------------------
@app.post("/indir")
def indir():
    params, error = parse_request(request.form)
    if error:
        return jsonify({"msg": error}), 400
    job = jobs.create(**params)
    return jsonify({"msg": "islem_basladi", "job_id": job.id})


@app.get("/progress")
def progress():
    job = jobs.latest()
    if job is None:
        return jsonify({"percent": "0%", "status": "idle"})
    return jsonify({
        "percent": f"{job.percent:.1f}%",
        "status": LEGACY_STATUS.get(job.status, job.status),
        "error": job.error,
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)