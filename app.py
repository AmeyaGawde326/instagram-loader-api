from __future__ import annotations

import shutil
import tempfile

import instaloader.exceptions
from flask import Flask, jsonify, request

from core import fetch_post, shortcode_from_url

app = Flask(__name__)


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
        try:
            post, media = fetch_post(shortcode, target_dir=tmp)
        except instaloader.exceptions.InstaloaderException as e:
            return jsonify({"error": str(e)}), 502
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    return jsonify({"shortcode": shortcode, "caption": post.caption, "media": media})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=2673)
