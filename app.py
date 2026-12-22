import io
import re
import tempfile
from pathlib import Path
from urllib.parse import quote, urlparse

from flask import Flask, jsonify, request, send_file
from yt_dlp import YoutubeDL

app = Flask(__name__)
BASE = Path(__file__).parent

# Her buton yalnızca kendi platformunun adreslerini kabul eder
HOSTS = {
    "youtube": r"(^|\.)(youtube\.com|youtu\.be)$",
    "instagram": r"(^|\.)instagram\.com$",
    "x": r"(^|\.)(x\.com|twitter\.com)$",
    "pinterest": r"(^|\.)(pin\.it|pinterest\.(com|[a-z]{2}|com\.[a-z]{2}|co\.[a-z]{2}))$",
}


@app.get("/")
def home():
    return send_file(BASE / "index.html")


@app.post("/api/download")
def download():
    data = request.get_json(silent=True) or {}
    url = str(data.get("url", "")).strip()
    pattern = HOSTS.get(data.get("platform"))
    parsed = urlparse(url)

    if (not pattern or parsed.scheme not in ("http", "https")
            or not re.search(pattern, parsed.hostname or "")):
        return jsonify(error="Bu bağlantı seçtiğin platforma ait değil."), 400

    with tempfile.TemporaryDirectory() as tmp:
        options = {
            "format": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
            "merge_output_format": "mp4",
            "outtmpl": f"{tmp}/%(title).80s.%(ext)s",
            "noplaylist": True,
            "playlist_items": "1",
            "quiet": True,
            # Giriş isteyen videolar için (tarayıcında oturum açıkken):
            # "cookiesfrombrowser": ("firefox",),
        }
        try:
            with YoutubeDL(options) as ydl:
                ydl.download([url])
            file = next(p for p in Path(tmp).iterdir() if p.is_file())
        except Exception as err:
            app.logger.error(err)
            return jsonify(error="Video indirilemedi. Bağlantı gizli, silinmiş "
                                 "veya giriş gerektiriyor olabilir."), 502
        content = io.BytesIO(file.read_bytes())
        name = file.name

    response = send_file(content, as_attachment=True, download_name=name)
    response.headers["X-Filename"] = quote(name)
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
