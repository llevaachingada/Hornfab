"""Extract verbatim code blocks from saved diyAudio pages, with post provenance.

Writes one file per code block and an index carrying page, post number, author, publication
time, permalink and SHA256. Classification is by content signature only; it does not decide
whether the block is a complete script.

Usage:
  python tools/ath_benchmark/extract_posts.py --src DIR --out DIR
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

ARTICLE = re.compile(r'<article[^>]*id="(js-post-\d+)"[^>]*>(.*?)</article>', re.S)
DATA_AUTHOR = re.compile(r'data-author="([^"]*)"')
NUM = re.compile(r"#\s*([\d,]{2,})")
AUTHOR = re.compile(r'class="[^"]*message-name[^"]*"[^>]*>(.*?)<', re.S)
TIME = re.compile(r'<time[^>]*datetime="([^"]+)"')
PERMALINK = re.compile(r'href="([^"]*/post-\d+[^"]*)"')
PRE = re.compile(r"<pre[^>]*>(.*?)</pre>", re.S)
EXPAND = re.compile(r'<div class="bbCodeBlock-expandContent[^"]*">(.*?)</div>', re.S)
BR = re.compile(r"<br\s*/?>\r?\n?")
TAG = re.compile(r"<[^>]+>")

SIGS = (
    ("ath_osse_block", re.compile(r"\bOSSE\s*=\s*\{")),
    ("ath_legacy", re.compile(r"Throat\.Diameter|Coverage\.Angle|Term\.s\s*=")),
    ("ath_rosse", re.compile(r"R-OSSE|R_OSSE|R\s*=\s*\d")),
    ("ath_script", re.compile(r"^\s*(OSSE|Morph\.|Mesh\.|ABEC\.|Throat\.)", re.M)),
    ("geo", re.compile(r"^Point\(\d+\)\s*=|^// Gmsh", re.M)),
    ("python", re.compile(r"^\s*(import|def|class)\s", re.M)),
)


def to_text(fragment: str) -> str:
    return html.unescape(TAG.sub("", BR.sub("\n", fragment)))


def dedent_keep(text: str) -> str:
    """Strip the HTML source's common leading indentation, preserving relative layout."""
    lines = text.splitlines()
    widths = [len(ln) - len(ln.lstrip("\t ")) for ln in lines if ln.strip()]
    if not widths:
        return text
    cut = min(widths)
    return "\n".join(ln[cut:] if ln.strip() else "" for ln in lines)


def classify(text: str) -> str:
    for name, rx in SIGS:
        if rx.search(text):
            return name
    return "other"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    index = []
    for page in sorted(args.src.glob("*.html")):
        raw = page.read_text(encoding="utf-8", errors="replace")
        for am in ARTICLE.finditer(raw):
            pid, body = am.group(1), am.group(2)
            dm = DATA_AUTHOR.search(am.group(0))
            m = NUM.search(body)
            num = m.group(1).replace(",", "") if m else None
            author = AUTHOR.search(body)
            when = TIME.search(body)
            link = PERMALINK.search(body)
            fragments = PRE.findall(body) + EXPAND.findall(body)
            seen_text = set()
            for k, frag in enumerate(fragments, 1):
                text = dedent_keep(to_text(frag)).strip("\r\n") + "\n"
                # XenForo indents only the first line of a block by the HTML nesting depth.
                text = text.lstrip("\t ")
                if len(text) < 80 or text in seen_text:
                    continue
                seen_text.add(text)
                kind = classify(text)
                stem = f"post_{num or pid}_{k:02d}"
                (args.out / f"{stem}.txt").write_text(text, encoding="utf-8", newline="\n")
                index.append(
                    {
                        "file": f"{stem}.txt",
                        "page_file": page.name,
                        "post_id": pid,
                        "post_number": num,
                        "author": (dm.group(1) if dm else None) or (html.unescape(TAG.sub("", author.group(1))).strip() if author else None),
                        "published": when.group(1) if when else None,
                        "permalink": html.unescape(link.group(1)) if link else None,
                        "kind": kind,
                        "bytes": len(text.encode("utf-8")),
                        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                        "first_line": text.splitlines()[0][:120] if text.splitlines() else "",
                    }
                )
    (args.out / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
    kinds = {}
    for row in index:
        kinds[row["kind"]] = kinds.get(row["kind"], 0) + 1
    print(json.dumps({"blocks": len(index), "kinds": kinds}, indent=2))


if __name__ == "__main__":
    main()
