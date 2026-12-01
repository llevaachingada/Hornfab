"""Paced, validating fetcher for direct (non-forum) public archives.

Standard library only. Saves bytes under reference/ath_benchmark_2026-11-30/direct_at_horns_2026-11-30/
(or --out), validates the file signature, hashes it, and writes/updates a manifest. It never
executes anything and never overwrites an existing file with different bytes.

Usage:
  python tools/ath_benchmark/fetch_direct.py --out DIR URL [URL ...]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

UA = "HornFab-reference-research/1.0 (personal research; contact: owner)"


def signature_status(data: bytes) -> str:
    if data[:4] == b"PK\x03\x04" or data[:4] == b"PK\x05\x06":
        return "zip"
    if data[:5] == b"7z\xbc\xaf\x27\x1c":
        return "7z"
    head = data[:400].lstrip()
    if head.startswith(b"ISO-10303-21"):
        return "step"
    low = data[:200].lower()
    if low.startswith(b"solid") or data[:4] == b"STL ":
        return "stl-ascii"
    if len(data) > 84 and data[80:84] in (b"\x00\x00\x00\x00",):
        return "stl-binary?"
    return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--delay", type=float, default=1.5)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"items": []}
    by_url = {m["url"]: m for m in manifest["items"]}

    for url in args.urls:
        name = unquote(Path(urlparse(url).path).name) or "download.bin"
        target = args.out / name
        rec = by_url.get(url, {})
        try:
            with urlopen(Request(url, headers={"User-Agent": UA}), timeout=60) as resp:
                status = resp.status
                ctype = resp.headers.get("Content-Type", "")
                data = resp.read(64 * 1024 * 1024 + 1)
            if len(data) > 64 * 1024 * 1024:
                raise ValueError("size limit exceeded")
            sha = hashlib.sha256(data).hexdigest()
            kind = signature_status(data)
            action = "kept"
            if target.exists():
                old = target.read_bytes()
                if hashlib.sha256(old).hexdigest() == sha:
                    action = "unchanged"
                else:
                    target = target.with_name(target.stem + f"__{sha[:8]}" + target.suffix)
                    target.write_bytes(data)
                    action = "saved_alt"
            else:
                target.write_bytes(data)
                action = "saved"
            rec = {
                "url": url,
                "http_status": status,
                "content_type": ctype,
                "path": str(target),
                "bytes": len(data),
                "sha256": sha,
                "signature": kind,
                "action": action,
                "acquired_utc": datetime.now(timezone.utc).isoformat(),
            }
            print(f"{action:12} {status} {kind:12} {len(data):9} {name}")
        except Exception as exc:  # a failure is a recorded result
            rec = {**rec, "url": url, "error": f"{type(exc).__name__}: {exc}",
                   "acquired_utc": datetime.now(timezone.utc).isoformat()}
            print(f"{'FAILED':12} {'-':3} {(''):12} {0:9} {name}  {exc}")
        by_url[url] = rec
        manifest["items"] = list(by_url.values())
        manifest["updated_utc"] = datetime.now(timezone.utc).isoformat()
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        time.sleep(args.delay)


if __name__ == "__main__":
    main()
