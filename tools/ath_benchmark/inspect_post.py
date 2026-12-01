"""Inspect one saved post: code containers, images, and the plain-text body."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ARTICLE = re.compile(r'<article[^>]*id="(js-post-\d+)"[^>]*>(.*?)</article>', re.S)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("page", type=Path)
    ap.add_argument("number")
    ap.add_argument("--chars", type=int, default=1200)
    args = ap.parse_args()
    raw = args.page.read_text(encoding="utf-8", errors="replace")
    for pid, body in ARTICLE.findall(raw):
        if re.search(rf"#\s*{re.escape(args.number)}", body):
            print("post", pid, "len", len(body))
            for token in ("bbCodeBlock", "<pre", "<code", "<img", "attachments/"):
                print(f"  {token}: {body.count(token)}")
            plain = re.sub(r"<[^>]+>", " ", body)
            plain = re.sub(r"\s+", " ", plain)
            print(plain[: args.chars])
            return
    print("not found", file=sys.stderr)
    raise SystemExit(1)


if __name__ == "__main__":
    main()
