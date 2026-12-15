"""Small retrieval helper for the Components measurement-acquisition lane (2026-12-14).

CPU and public HTTP only. No access restrictions are bypassed: a 403/404 is recorded as a failed
acquisition outcome, never retried with credentials or workarounds. Downloaded bytes are stored
under ``sources/cache`` for reproducible extraction and hashing; they remain the property of the
original publisher and are reference copies, not redistributed data.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

RESEARCH = Path(__file__).resolve().parents[1]
CACHE = RESEARCH / "sources" / "cache"
PAGES = RESEARCH / "sources" / "pages"
LINKS = RESEARCH / "sources" / "page_links"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def get(url: str, *, timeout: int = 35, headers: dict | None = None) -> tuple[int, dict, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers or {}), b""
    except Exception as exc:  # noqa: BLE001 - network failures are recorded outcomes
        return -1, {"error": f"{type(exc).__name__}: {exc}"}, b""


def fetch_to_cache(url: str, relpath: str, *, min_bytes: int = 200, sleep: float = 0.1) -> dict:
    """Fetch ``url`` into ``sources/cache/<relpath>`` and return a provenance dict."""
    dest = CACHE / relpath
    if dest.exists() and dest.stat().st_size >= min_bytes:
        data = dest.read_bytes()
        return {"url": url, "path": str(dest.relative_to(RESEARCH)).replace("\\", "/"),
                "status": 200, "cached": True, "bytes": len(data), "sha256": sha256_hex(data),
                "content_type": "", "retrieved_utc": now_utc(), "error": ""}
    status, hdrs, data = get(url)
    ok = status == 200 and len(data) >= min_bytes
    if ok:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    time.sleep(sleep)
    return {
        "url": url,
        "path": str(dest.relative_to(RESEARCH)).replace("\\", "/") if ok else "",
        "status": status,
        "cached": False,
        "bytes": len(data),
        "sha256": sha256_hex(data) if ok else "",
        "content_type": hdrs.get("Content-Type", "") or hdrs.get("content-type", ""),
        "retrieved_utc": now_utc(),
        "error": str(hdrs.get("error", "")),
    }


def save_page(slug: str, url: str) -> Path | None:
    """Fetch an HTML page to ``sources/pages/<slug>.html``; returns the path when successful."""
    status, hdrs, data = get(url)
    if status != 200 or not data:
        return None
    PAGES.mkdir(parents=True, exist_ok=True)
    path = PAGES / f"{slug}.html"
    path.write_bytes(data)
    meta = {
        "slug": slug, "url": url, "status": status, "bytes": len(data),
        "sha256": sha256_hex(data), "retrieved_utc": now_utc(),
    }
    (PAGES / f"{slug}.meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return path
