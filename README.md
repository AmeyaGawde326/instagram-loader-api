# Instagram Post Downloader API

> This repo was built for a personal n8n and openclaw workflow that automatically downloads and remixes Instagram posts using Nano Banana for managing Instagram pages.

A Flask HTTP API that fetches a public Instagram post (image, video, or carousel) by URL and returns the media as base64-encoded strings along with the caption. Nothing is written to disk permanently.

---

## Project structure

| File                    | Purpose                                                                 |
|-------------------------|-------------------------------------------------------------------------|
| `core.py`               | Shared logic — URL parsing, instaloader setup, and post fetching        |
| `app.py`                | Flask server — exposes `POST /v1/post`, calls `core.py`                 |
| `instagram-loader.py`   | CLI tool — downloads a post to disk for testing, also calls `core.py`  |
| `requirements.txt`      | Python dependencies                                                     |
| `Dockerfile`            | Container definition for running the Flask server                       |

Both `app.py` and `instagram-loader.py` are thin wrappers around `core.py`, so any shared logic only needs to be changed in one place.

---

## Dependencies

| Library                                       | Version  | Purpose                                                                                                                                                                                     |
| --------------------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [instaloader](https://instaloader.github.io/) | `>=4.10` | Fetches and downloads Instagram posts (images, videos, carousels) using the public Instagram API. Handles shortcode resolution, multi-image carousels, and optional authenticated sessions. |
| [Flask](https://flask.palletsprojects.com/)   | `>=3.0`  | Lightweight Python web framework used to expose the HTTP POST endpoint.                                                                                                                     |

Both are declared in `requirements.txt` and installed automatically via `pip` or the Docker build.

---

## Requirements

- Python 3.10+
- Or Docker

---

## Running locally

```bash
pip install -r requirements.txt
python app.py
```

The server starts on `http://localhost:2673`.

---

## Running with Docker

```bash
docker build -t instagram-loader .
docker run -p 2673:2673 instagram-loader
```

To use Instagram credentials (recommended to avoid rate limits):

```bash
docker run -p 2673:2673 \
  -e INSTALOADER_USERNAME=your_username \
  -e INSTALOADER_PASSWORD=your_password \
  instagram-loader
```

---

## Environment variables

| Variable               | Description                                   | Required |
| ---------------------- | --------------------------------------------- | -------- |
| `INSTALOADER_USERNAME` | Instagram username for authenticated requests | No       |
| `INSTALOADER_PASSWORD` | Instagram password for authenticated requests | No       |

---

## API

### `POST /v1/post`

Fetches a public Instagram post and returns its media as base64.

**Request**

```
Content-Type: application/json
```

```json
{
  "url": "https://www.instagram.com/p/SHORTCODE/"
}
```

Supported URL formats:

- `https://www.instagram.com/p/SHORTCODE/`
- `https://www.instagram.com/reel/SHORTCODE/`
- `https://www.instagram.com/tv/SHORTCODE/`

**Response `200 OK`**

```json
{
  "shortcode": "SHORTCODE",
  "caption": "Post caption text here...",
  "media": [
    {
      "filename": "2024-01-01_post.jpg",
      "type": "image",
      "data": "<base64-encoded bytes>"
    },
    {
      "filename": "2024-01-01_post.mp4",
      "type": "video",
      "data": "<base64-encoded bytes>"
    }
  ]
}
```

| Field              | Type   | Description                        |
| ------------------ | ------ | ---------------------------------- |
| `shortcode`        | string | Instagram post shortcode           |
| `caption`          | string | Post caption (null if none)        |
| `media`            | array  | List of media items                |
| `media[].filename` | string | Original filename from instaloader |
| `media[].type`     | string | `"image"` or `"video"`             |
| `media[].data`     | string | Base64-encoded file contents       |

**Error responses**

| Status | Cause                                  |
| ------ | -------------------------------------- |
| `400`  | Missing or invalid URL in request body |
| `502`  | Instagram fetch or download failed     |

---

## CLI (for testing)

`instagram-loader.py` is a command-line tool that uses the same `core.py` logic but saves files to disk. Useful for testing without running the server.

```bash
python instagram-loader.py https://www.instagram.com/p/SHORTCODE/
```

Options:

| Flag         | Description                                                        | Default       |
|--------------|--------------------------------------------------------------------|---------------|
| `url`        | Full Instagram post/reel URL (required)                            |               |
| `-o / --output` | Directory to save downloaded files                              | `./downloads` |
| `--login`    | Instagram username (password read from `INSTALOADER_PASSWORD` env) |               |

Output is saved to `<output>/<shortcode>/` and the caption + file list is printed to stdout.

---

## Notes

- Only public posts are supported without credentials. Private posts require `INSTALOADER_USERNAME` / `INSTALOADER_PASSWORD`.
- Media is processed entirely in memory (temp dir cleaned up after each request).
- Instagram may rate-limit unauthenticated requests. Using a logged-in account reduces this risk.
