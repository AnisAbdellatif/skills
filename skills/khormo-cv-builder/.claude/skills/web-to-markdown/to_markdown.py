"""
Convert a web page (URL) or a saved HTML file to compact Markdown.

Usage:
    uv run python to_markdown.py <url-or-html-file> [output.md]

Prints the Markdown (or writes it to output.md) plus a size report on stderr.
"""

import os
import re
import sys
import urllib.request

from bs4 import BeautifulSoup          # installed with markdownify
from markdownify import markdownify

# Page chrome that costs tokens but carries no CV/job content
NOISE = ["script", "style", "noscript", "svg", "iframe", "form", "button",
         "nav", "header", "footer", "aside", "img", "picture", "video"]


def load(src):
    if os.path.exists(src):
        with open(src, encoding="utf-8", errors="ignore") as f:
            return f.read()
    req = urllib.request.Request(src, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        "Accept-Language": "en,fr;q=0.8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", errors="ignore")


def to_markdown(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(NOISE):
        tag.decompose()
    # Prefer the main content block when the page marks one
    root = soup.find("main") or soup.find("article") or soup.body or soup
    md = markdownify(str(root), heading_style="ATX", bullets="-", strip=["a"])
    md = re.sub(r"[ \t]+\n", "\n", md)          # trailing spaces
    return re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("Usage: uv run python to_markdown.py <url-or-html-file> [output.md]")
    html = load(sys.argv[1])
    md = to_markdown(html)
    if len(sys.argv) == 3:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(md)
    else:
        sys.stdout.write(md)
    print(f"[to_markdown] HTML {len(html):,} chars -> Markdown {len(md):,} chars "
          f"({100 - 100 * len(md) // max(len(html), 1)}% smaller)", file=sys.stderr)
    if len(md) < 500 or re.search(r"sign in to view|authwall|join now to see", md, re.IGNORECASE):
        print("[to_markdown] WARNING: login wall or JavaScript page; content is partial. "
              "Ask the user to save the page as HTML while logged in (Cmd/Ctrl+S) "
              "and pass that file, or export a PDF.", file=sys.stderr)
