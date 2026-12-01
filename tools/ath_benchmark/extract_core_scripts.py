"""Extract verbatim Ath script blocks from the saved ATH CORE page (CC BY 4.0).

Input: reference/ath_benchmark_2026-11-30/CORE_2026/source.html (raw bytes saved by
acquire_sources.py). Output: one file per <div class="ath-code"> block, decoded as UTF-8,
with HTML entities resolved and the original whitespace preserved. Also writes a SHA256
index so the extracted text can be traced back to the archived page bytes.

No network access, no interpretation of the scripts: byte provenance only.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

BLOCK = re.compile(r'<div class="ath-code">(.*?)</div>', re.S)


def strip_tags(fragment: str) -> str:
    # The page wraps code in <div class="ath-code"> with no inner markup except <br>.
    text = re.sub(r"<br\s*/?>", "\n", fragment)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    raw = args.html.read_bytes()
    args.out.mkdir(parents=True, exist_ok=True)
    blocks = BLOCK.findall(raw.decode("utf-8", "strict"))
    rows = []
    for i, frag in enumerate(blocks, 1):
        text = strip_tags(frag)
        # Preserve interior whitespace; normalise only the outer edge.
        text = text.strip("\r\n") + "\n"
        name = f"core_block_{i:02d}.ath"
        (args.out / name).write_text(text, encoding="utf-8", newline="\n")
        rows.append(
            {
                "file": name,
                "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "bytes": len(text.encode("utf-8")),
                "first_line": text.splitlines()[0] if text.splitlines() else "",
            }
        )
    (args.out / "extract_index.json").write_text(
        json.dumps(
            {
                "source_html_sha256": hashlib.sha256(raw).hexdigest(),
                "block_count": len(rows),
                "blocks": rows,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
