"""Extract verbatim script blocks from a saved forum post HTML fragment.

The forum stores code in <pre> (XenForo bbCodeBlock). This tool unescapes entities,
preserves interior whitespace, and writes one .ath file per block plus an index with
SHA256 hashes. It records provenance in the filename only; the caller owns the manifest.

Usage:
  python tools/ath_benchmark/extract_post_scripts.py --html POST.html --out DIR --stem post_12088
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

PRE = re.compile(r"<pre[^>]*>(.*?)</pre>", re.S)


def to_text(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", fragment)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stem", required=True)
    args = ap.parse_args()
    raw = args.html.read_bytes()
    args.out.mkdir(parents=True, exist_ok=True)
    blocks = PRE.findall(raw.decode("utf-8", "replace"))
    rows = []
    for i, frag in enumerate(blocks, 1):
        text = to_text(frag).strip("\r\n") + "\n"
        name = f"{args.stem}_block_{i:02d}.ath"
        (args.out / name).write_text(text, encoding="utf-8", newline="\n")
        rows.append(
            {
                "file": name,
                "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "bytes": len(text.encode("utf-8")),
                "first_line": text.splitlines()[0] if text.splitlines() else "",
            }
        )
    index = {
        "source_html": str(args.html),
        "source_html_sha256": hashlib.sha256(raw).hexdigest(),
        "block_count": len(rows),
        "blocks": rows,
    }
    (args.out / f"{args.stem}_index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print(json.dumps(rows, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
