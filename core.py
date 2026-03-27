from __future__ import annotations

import base64
import os
import re

import instaloader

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
        raise ValueError(
            "Not a recognized Instagram post URL. Expected a link like:\n"
            "  https://www.instagram.com/p/SHORTCODE/\n"
            "  https://www.instagram.com/reel/SHORTCODE/"
        )
    return m.group(1)


def build_loader(target_dir: str | None = None, login: str | None = None) -> instaloader.Instaloader:
    kwargs = dict(
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        compress_json=False,
    )
    if target_dir:
        kwargs["dirname_pattern"] = target_dir

    L = instaloader.Instaloader(**kwargs)

    user = login or os.environ.get("INSTALOADER_USERNAME")
    pwd = os.environ.get("INSTALOADER_PASSWORD")
    if user and pwd:
        L.login(user, pwd)
    elif user and not pwd:
        import getpass
        L.login(user, getpass.getpass("Instagram password: "))
    return L


def fetch_post(shortcode: str, target_dir: str, login: str | None = None) -> tuple[instaloader.Post, list[dict]]:
    """Download a post to target_dir and return (post, media_list).

    Each item in media_list has keys: filename, type, data (base64).
    """
    L = build_loader(target_dir=target_dir, login=login)

    post = instaloader.Post.from_shortcode(L.context, shortcode)
    L.download_post(post, target=target_dir)

    media = []
    for entry in sorted(os.scandir(target_dir), key=lambda e: e.name):
        ext = os.path.splitext(entry.name)[1].lower()
        if ext in MEDIA_EXTENSIONS:
            with open(entry.path, "rb") as fh:
                media.append({
                    "filename": entry.name,
                    "type": "video" if ext in VIDEO_EXTENSIONS else "image",
                    "data": base64.b64encode(fh.read()).decode(),
                })

    return post, media
