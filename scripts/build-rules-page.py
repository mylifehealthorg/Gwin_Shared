#!/usr/bin/env python3
"""Rebuild the "Exact rule text" in docs/rules.html from instructions/*.md.

Supports: any AI coding tool or a plain terminal. Needs Python 3.8 or later. Uses git for the commit stamp.

Usage: build-rules-page.py [--check]

The page is both the template and the output. This script changes only the "Exact rule text" blocks and the
commit stamp. People write the titles, summaries, changelog and styles in the page itself.
--check writes nothing, and exits 1 if the page is out of date.
"""
import argparse
import html
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "rules.html"
RULES_DIR = ROOT / "instructions"
NOT_RULES = {"README.md", "RULES.md"}

# One rule card: the generated text, then the source link that names the rule file.
BLOCK = re.compile(
    r'(?P<open><div class="full">)(?P<body>(?:(?!<div class="full">).)*?)'
    r'(?P<close></div>\s*<p class="src"><a href="[^"]*/instructions/(?P<file>[^"/]+\.md)">)',
    re.S,
)


def warn(message):
    print(f"warning: {message}", file=sys.stderr)


def inline(text):
    """Inline code, bold and italic. Text inside code is not formatted."""
    codes = []

    def stash(match):
        codes.append(match[1])
        return f"\0{len(codes) - 1}\0"

    out = re.sub(r"`([^`]+)`", stash, html.escape(text, quote=False))
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", out)
    return re.sub(r"\0(\d+)\0", lambda m: f"<code>{codes[int(m[1])]}</code>", out)


def render(path):
    """Paragraphs and nested lists, which is all the rule files use. Stop on other Markdown."""
    items = []  # [indent, list tag or None, text]
    gap = True
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.startswith("## "):
            continue
        if not line.strip():
            gap = True
            continue
        if re.match(r"\s*(#|```|~~~|\||>)", line) or "](" in line:
            sys.exit(f"error: instructions/{path.name}:{number}: this script cannot show this Markdown. "
                     "It shows only paragraphs, lists, code spans, bold and italic.")
        match = re.match(r"(\s*)(-|\d+\.)\s+(.*)", line)
        if match:
            items.append([len(match[1]), "ul" if match[2] == "-" else "ol", match[3]])
        elif items and not gap:
            items[-1][2] += " " + line.strip()
        else:
            items.append([0, None, line.strip()])
        gap = False

    out, stack = [], []
    for indent, tag, body in items:
        while stack and (tag is None or indent < stack[-1][0]):
            out.append(f"</li></{stack.pop()[1]}>")
        if tag is None:
            out.append(f"<p>{inline(body)}</p>")
            continue
        if stack and indent == stack[-1][0]:
            out.append("</li>")
        else:
            out.append(f"<{tag}>")
            stack.append((indent, tag))
        out.append(f"<li>{inline(body)}")
    while stack:
        out.append(f"</li></{stack.pop()[1]}>")
    return "".join(out)


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def stamp(names):
    """(short hash, date) of the last commit that changed a rule file, or None if that is not known."""
    paths = [f"instructions/{name}" for name in names]
    try:
        if git("status", "--porcelain", "--", *paths):
            warn("rule files have changes that are not committed. The commit stamp stays as it is. "
                 "Commit them, then run this script again.")
            return None
        if git("rev-parse", "--is-shallow-repository") == "true":
            warn("this is a shallow clone. The commit stamp stays as it is.")
            return None
        found = git("log", "-1", "--abbrev=7", "--format=%h %cs", "--", *paths).split()
    except (OSError, subprocess.CalledProcessError):
        warn("git did not answer. The commit stamp stays as it is.")
        return None
    return tuple(found) if found else None


def build(page):
    names = sorted(p.name for p in RULES_DIR.glob("*.md") if p.name not in NOT_RULES)
    cards = [m["file"] for m in BLOCK.finditer(page)]
    if sorted(cards) != names:
        missing = ", ".join(sorted(set(names) - set(cards))) or "none"
        extra = ", ".join(sorted(set(cards) - set(names))) or "none"
        sys.exit("error: docs/rules.html must have one card for each rule file. "
                 f"Rule files with no card: {missing}. Cards with no rule file: {extra}. "
                 "Add or remove the card in the page, then run this script again.")

    page = BLOCK.sub(lambda m: m["open"] + render(RULES_DIR / m["file"]) + m["close"], page)

    found = stamp(names)
    if found:
        commit, date = found
        page, in_comment = re.subn(r"(Snapshot of instructions/ at commit )[0-9a-f]+", rf"\g<1>{commit}", page)
        page, in_footer = re.subn(r"(shows the rules at commit <code>)[0-9a-f]+(</code> \()[\d-]+(\))",
                                  rf"\g<1>{commit}\g<2>{date}\g<3>", page)
        if in_comment != 1 or in_footer != 1:
            sys.exit("error: the commit stamp is not where this script expects it in docs/rules.html.")
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if the page is out of date")
    args = parser.parse_args()

    old = PAGE.read_text(encoding="utf-8")
    new = build(old)
    if new == old:
        print("docs/rules.html is up to date.")
        return 0
    if args.check:
        print("docs/rules.html is out of date. Run scripts/build-rules-page.")
        return 1
    PAGE.write_bytes(new.encode("utf-8"))
    print("docs/rules.html rebuilt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
