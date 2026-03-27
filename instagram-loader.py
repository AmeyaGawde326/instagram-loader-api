"""
Download a single public Instagram post (image, video, or carousel) from its URL.

Uses Instaloader: https://instaloader.github.io/
For private posts or heavy rate limits, log in via env INSTALOADER_USERNAME / INSTALOADER_PASSWORD
or pass --login USER (you will be prompted for the password).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import instaloader


POST_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?instagram\.com/(?:p|reel|tv)/([A-Za-z0-9_-]+)",
    re.IGNORECASE,
)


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


def build_loader(login: str | None) -> instaloader.Instaloader:
    L = instaloader.Instaloader(
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        compress_json=False,
    )
    user = login or os.environ.get("INSTALOADER_USERNAME")
    pwd = os.environ.get("INSTALOADER_PASSWORD")
    if user and pwd:
        L.login(user, pwd)
    elif user and not pwd:
        import getpass

        L.login(user, getpass.getpass("Instagram password: "))
    return L


def main() -> int:
    p = argparse.ArgumentParser(
        description="Download media from an Instagram post or reel URL."
    )
    p.add_argument("url", help="Full Instagram post/reel URL")
    p.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("downloads"),
        help="Directory to save files (default: ./downloads)",
    )
    p.add_argument(
        "--login",
        metavar="USERNAME",
        help="Instagram username (password from INSTALOADER_PASSWORD or prompt)",
    )
    args = p.parse_args()

    try:
        shortcode = shortcode_from_url(args.url)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2

    post_dir = args.output / shortcode
    post_dir.mkdir(parents=True, exist_ok=True)
    L = build_loader(args.login)

    try:
        post = instaloader.Post.from_shortcode(L.context, shortcode)
    except instaloader.exceptions.InstaloaderException as e:
        print(f"Could not load post: {e}", file=sys.stderr)
        return 1

    try:
        L.download_post(post, target=str(post_dir))
    except instaloader.exceptions.InstaloaderException as e:
        print(f"Download failed: {e}", file=sys.stderr)
        return 1

    print(f"Saved under: {post_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
