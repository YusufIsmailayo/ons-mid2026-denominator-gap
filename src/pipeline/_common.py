"""Shared helpers for the pipeline.

I keep every raw payload in Bronze exactly as the server sent it, with a dated
filename and a SHA-256 in that source's metadata.json. Nothing downstream is
allowed to read from the web; it reads from Bronze, so any number in the piece
can be traced back to bytes I can checksum.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import html as html_lib
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
BRONZE = ROOT / "data" / "bronze"
SILVER = ROOT / "data" / "silver"
GOLD = ROOT / "data" / "gold"

# A plain, generic client name. I don't put anything personal in requests.
HEADERS = {"User-Agent": "Mozilla/5.0 (research client; open-data pipeline)"}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_meta(folder: Path) -> dict:
    meta_path = folder / "metadata.json"
    if meta_path.exists():
        return json.loads(meta_path.read_text(encoding="utf-8"))
    return {"fetches": []}


def record(source_id: str, path: Path, url: str, description: str,
           fetched_utc: str, http_status: int | None, content_type: str | None) -> dict:
    """Add one file to a source's metadata.json (idempotent on file name)."""
    folder = BRONZE / source_id
    meta = _load_meta(folder)
    entry = {
        "file": path.name,
        "url": url,
        "description": description,
        "fetched_utc": fetched_utc,
        "http_status": http_status,
        "content_type": content_type,
        "bytes": path.stat().st_size,
        "sha256": sha256_of(path),
        "licence": "Open Government Licence v3.0",
    }
    meta["fetches"] = [e for e in meta["fetches"] if e["file"] != path.name] + [entry]
    (folder / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return entry


def fetch(source_id: str, url: str, stem: str, ext: str, description: str) -> dict:
    """Fetch a URL into Bronze under a dated name and record its checksum.

    I fail loudly on anything other than HTTP 200 rather than save an error
    page and mistake it for the source later.
    """
    folder = BRONZE / source_id
    folder.mkdir(parents=True, exist_ok=True)
    # ONS rate-limits bursts (HTTP 429). I pause between requests and back off
    # on 429 rather than hammer the site.
    for wait in (0, 15, 45, 90):
        time.sleep(max(wait, 3))
        resp = requests.get(url, headers=HEADERS, timeout=60)
        if resp.status_code != 429:
            break
        print(f"  429 from ONS; backing off before retrying {url}")
    if resp.status_code != 200:
        raise RuntimeError(f"{url} returned HTTP {resp.status_code}")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    path = folder / f"{stem}__fetched_{ts}.{ext}"
    path.write_bytes(resp.content)
    return record(source_id, path, resp.url, description, ts,
                  resp.status_code, resp.headers.get("Content-Type"))


def latest(source_id: str, stem: str) -> Path:
    """The most recent dated snapshot of a given stem in a source folder."""
    files = sorted((BRONZE / source_id).glob(f"{stem}__fetched_*"))
    if not files:
        raise FileNotFoundError(f"No Bronze snapshot for {source_id}/{stem}")
    return files[-1]


def verify_bronze() -> list[str]:
    """Re-hash every recorded file; return a list of mismatches (empty = clean)."""
    problems = []
    for meta_path in BRONZE.glob("*/metadata.json"):
        for e in json.loads(meta_path.read_text(encoding="utf-8"))["fetches"]:
            p = meta_path.parent / e["file"]
            if not p.exists():
                problems.append(f"missing: {p}")
            elif sha256_of(p) != e["sha256"]:
                problems.append(f"checksum changed: {p}")
    return problems


def html_to_lines(raw: str) -> list[str]:
    """Strip an ONS page to its visible text, one block element per line."""
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", raw)
    t = re.sub(r"(?i)<br\s*/?>|</(p|li|h\d|div|tr|td|th)>", "\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = html_lib.unescape(t)
    return [ln.strip() for ln in t.split("\n") if ln.strip()]


def section_lines(raw: str, section_id: str) -> list[str]:
    """Visible text of one bulletin section, found by its HTML id."""
    m = re.search(rf'id="{re.escape(section_id)}".*?</section>', raw, flags=re.S)
    if not m:
        raise ValueError(f"section id={section_id!r} not found")
    return html_to_lines(m.group(0))
