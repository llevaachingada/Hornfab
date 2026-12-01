"""Index saved diyAudio thread pages: posts, authors, dates, permalinks, attachments.

Second pass fix: XenForo renders file attachments as `<a class="file-preview"
href="/community/attachments/slot-zip.935263/">` followed by
`<span class="file-name" title="slot.zip">`. The filename lives in the title attribute, not in
the link text, and the block can sit outside the article body. This version associates every
attachment with the last `<article id="js-post-...">` that starts before it, and reads the
filename from the nearest following `title`.

Usage:
  python tools/ath_benchmark/parse_forum_pages.py --src DIR --out DIR
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

ARTICLE = re.compile(r'<article[^>]*id="(js-post-\d+)"[^>]*>', re.S)
DATA_AUTHOR = re.compile(r'data-author="([^"]*)"')
NUM = re.compile(r"#\s*([\d,]{2,})")
AUTHOR = re.compile(r'class="[^"]*message-name[^"]*"[^>]*>(.*?)<', re.S)
TIME = re.compile(r'<time[^>]*datetime="([^"]+)"')
PERMALINK = re.compile(r'href="([^"]*/post-\d+[^"]*)"')
ATTACH = re.compile(r'href="([^"]*/attachments/[^"]*)"')
TITLE = re.compile(r'title="([^"]+\.[A-Za-z0-9]{1,5})"')
PRE = re.compile(r"<pre[^>]*>(.*?)</pre>", re.S)
TAG = re.compile(r"<[^>]+>")


def text(fragment: str) -> str:
    return html.unescape(TAG.sub("", fragment)).strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    posts, attachments = [], []
    for page in sorted(args.src.glob("*.html")):
        raw = page.read_text(encoding="utf-8", errors="replace")
        page_sha = hashlib.sha256(page.read_bytes()).hexdigest()
        starts = []
        for m in ARTICLE.finditer(raw):
            a = DATA_AUTHOR.search(m.group(0))
            starts.append((m.start(), m.group(1), a.group(1) if a else None))

        for i, (start, pid, data_author) in enumerate(starts):
            end = starts[i + 1][0] if i + 1 < len(starts) else len(raw)
            body = raw[start:end]
            m = NUM.search(body)
            num = m.group(1).replace(",", "") if m else None
            author = AUTHOR.search(body)
            when = TIME.search(body)
            link = PERMALINK.search(body)
            pres = [len(text(p)) for p in PRE.findall(body)]
            atts = []
            for am in ATTACH.finditer(body):
                href = am.group(1)
                window = body[am.end(): am.end() + 1200]
                t = TITLE.search(window)
                label = t.group(1) if t else href.rstrip("/").rsplit("/", 1)[-1]
                atts.append({"url": html.unescape(href), "label": label})
                attachments.append(
                    {
                        "page_file": page.name,
                        "post_number": num,
                        "post_id": pid,
                        "url": html.unescape(href),
                        "label": label,
                    }
                )
            posts.append(
                {
                    "page_file": page.name,
                    "page_sha256": page_sha,
                    "post_id": pid,
                    "post_number": num,
                    "author": data_author or (text(author.group(1)) if author else None),
                    "published": when.group(1) if when else None,
                    "permalink": html.unescape(link.group(1)) if link else None,
                    "code_blocks": pres,
                    "attachments": atts,
                }
            )

    (args.out / "posts.ndjson").write_text(
        "\n".join(json.dumps(p, ensure_ascii=False) for p in posts) + "\n", encoding="utf-8"
    )
    (args.out / "attachments.json").write_text(
        json.dumps(attachments, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps({"pages": len(list(args.src.glob('*.html'))), "posts": len(posts),
                      "attachments": len(attachments)}, indent=2))


if __name__ == "__main__":
    main()
