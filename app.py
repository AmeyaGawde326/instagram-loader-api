from __future__ import annotations

import base64
import os
import re
import shutil
import tempfile

import instaloader
from flask import Flask, jsonify, request

app = Flask(__name__)

POST_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?instagram\.com/(?:p|reel|tv)/([A-Za-z0-9_-]+)",
    re.IGNORECASE,
)

MEDIA_EXTENSIONS = {".jpg", ".jpeg", ".png", ".mp4", ".webp"}
VIDEO_EXTENSIONS = {".mp4"}


def shortcode_from_url(url: str) -> str:
    url = url.strip()
    m = POST_URL_RE.search(url)
    if not m:
        raise ValueError("Not a recognized Instagram post URL.")
    return m.group(1)


def build_loader(target_dir: str) -> instaloader.Instaloader:
    L = instaloader.Instaloader(
        dirname_pattern=target_dir,
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        compress_json=False,
    )
    user = os.environ.get("INSTALOADER_USERNAME")
    pwd = os.environ.get("INSTALOADER_PASSWORD")
    if user and pwd:
        L.login(user, pwd)
    return L


@app.post("/v1/post")
def download_post():
    body = request.get_json(silent=True) or {}
    url = body.get("url", "").strip()

    if not url:
        return jsonify({"error": "Missing 'url' in request body"}), 400

    try:
        shortcode = shortcode_from_url(url)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    tmp = tempfile.mkdtemp()
    try:
        L = build_loader(tmp)

        try:
            post = instaloader.Post.from_shortcode(L.context, shortcode)
        except instaloader.exceptions.InstaloaderException as e:
            return jsonify({"error": f"Could not load post: {e}"}), 502

        try:
            L.download_post(post, target=tmp)
        except instaloader.exceptions.InstaloaderException as e:
            return jsonify({"error": f"Download failed: {e}"}), 502

        media = []
        for f in sorted(os.scandir(tmp), key=lambda e: e.name):
            ext = os.path.splitext(f.name)[1].lower()
            if ext in MEDIA_EXTENSIONS:
                with open(f.path, "rb") as fh:
                    media.append({
                        "filename": f.name,
                        "type": "video" if ext in VIDEO_EXTENSIONS else "image",
                        "data": base64.b64encode(fh.read()).decode(),
                    })
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    return jsonify({"shortcode": shortcode, "caption": post.caption, "media": media})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=2673)
