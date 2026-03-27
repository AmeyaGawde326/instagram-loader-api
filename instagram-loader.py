"""
Download a single public Instagram post (image, video, or carousel) from its URL.

Uses Instaloader: https://instaloader.github.io/
For private posts or heavy rate limits, log in via env INSTALOADER_USERNAME / INSTALOADER_PASSWORD
or pass --login USER (you will be prompted for the password).
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import instaloader.exceptions

from core import fetch_post, shortcode_from_url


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

    tmp = tempfile.mkdtemp()
    try:
        try:
            post, media = fetch_post(shortcode, target_dir=tmp, login=args.login)
        except instaloader.exceptions.InstaloaderException as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1

        out_dir = args.output / shortcode
        out_dir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(tmp, str(out_dir), dirs_exist_ok=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"Saved under: {out_dir.resolve()}")
    print(f"Caption: {post.caption}")
    for item in media:
        print(f"  [{item['type']}] {item['filename']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
