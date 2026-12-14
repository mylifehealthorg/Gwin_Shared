#!/usr/bin/env python3
"""Rebuild the "Exact rule text" in docs/rules.html from instructions/*.md.

Supports: any AI coding tool or a plain terminal. Needs Python 3.8 or later. Uses git for the commit stamp.

Usage: build-rules-page.py [--check]

The page is both the template and the output. This script changes only the "Exact rule text" blocks and the
commit stamp. People write the titles, summaries, changelog and styles in the page itself. The script does not
read the "##" title of a rule file.
--check writes nothing, and exits 1 if the rule text on the page is out of date. It does not check the commit
stamp, because a merge can change which commit is correct without a change to the text.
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
# The two places that show the commit stamp: the head comment and the footer.
IN_COMMENT = re.compile(r"(Snapshot of instructions/ at commit )[0-9a-f]+")
IN_FOOTER = re.compile(r"(shows the rules at commit <code>)[0-9a-f]+(</code> \()[\d-]+(\))")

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
    # As in Markdown, no space is allowed directly inside the asterisks. "*.md or *.sh" stays plain.
    out = re.sub(r"\*\*(?!\s)(.+?)(?<!\s)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w*])\*(?![\s*])([^*\n]*[^\s*])\*(?![\w*])", r"<em>\1</em>", out)
    return re.sub(r"\0(\d+)\0", lambda m: f"<code>{codes[int(m[1])]}</code>", out)


# Markdown inside a paragraph or list item that inline() cannot show. Code spans are removed before this test.
BAD_INLINE = re.compile(
    r"\]\(|\]\[|~~|``"  # links, strikethrough, double-backtick code
    r"|\\[!-/:-@\[-`{-~]"  # backslash escapes
    r"|(?<!\w)_{1,2}(?!\s)[^_]+(?<!\s)_{1,2}(?!\w)"  # underscore italic and bold
)
# Lines that start Markdown this script cannot show. "#13" is not a heading, because no space follows "#".
BAD_LINE = re.compile(
    r"\s*(#{1,6}(\s|$)|```|~~~|\||>|[*+](\s|$))"
    r"|\s*(=+|-+|(\*\s*){3,}|(_\s*){3,}|(-\s*){3,})\s*$"  # horizontal lines and underlined headings
)


def stop(path, number):
    sys.exit(f"error: instructions/{path.name}:{number}: this script cannot show this Markdown. "
             "It shows only a first '##' title, paragraphs, '-' and '1.' lists, code spans, bold and italic.")


def in_ordered_list(items, indent):
    """True if a numbered list is open at this indent."""
    for item in reversed(items):
        if item["tag"] is None or item["indent"] < indent:
            return False
        if item["indent"] == indent:
            return item["tag"] == "ol"
    return False


def parse(path):
    """Split a rule file into paragraphs and list items. Stop on Markdown that cannot be shown."""
    items = []
    gap, title_possible = True, True
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            gap = True
            continue
        if title_possible:
            title_possible = False
            if line.startswith("## "):
                continue
        if BAD_LINE.match(line):
            stop(path, number)
        indent = len(line) - len(line.lstrip())
        in_list = bool(items) and items[-1]["tag"] is not None
        match = re.match(r"\s*(-|(\d+)([.)]))\s+(.*)", line)
        # Only "1." can start a numbered list in the middle of a text. Another number is a wrapped line.
        if match and match[2] and int(match[2]) != 1 and not gap and not in_ordered_list(items, indent):
            match = None
        if match:
            if match[3] == ")" or (indent >= 4 and not in_list):  # "1)" list, or an indented code block
                stop(path, number)
            items.append({"indent": indent, "tag": "ol" if match[2] else "ul",
                          "start": int(match[2] or 1), "text": match[4], "line": number})
        elif items and not gap:
            items[-1]["text"] += " " + line.strip()
        elif indent:  # an indented code block, or a second paragraph in a list item
            stop(path, number)
        else:
            items.append({"indent": 0, "tag": None, "start": 1, "text": line.strip(), "line": number})
        gap = False
    for item in items:
        if BAD_INLINE.search(re.sub(r"(?<!`)`[^`]+`(?!`)", "", item["text"])):
            stop(path, item["line"])
    return items


def render(path):
    """Paragraphs and nested lists, which is all the rule files use."""
    out, stack = [], []  # stack of (indent, list tag)
    for item in parse(path):
        indent, tag = item["indent"], item["tag"]
        while stack and (tag is None or indent < stack[-1][0]):
            out.append(f"</li></{stack.pop()[1]}>")
        if tag is None:
            out.append(f"<p>{inline(item['text'])}</p>")
            continue
        if stack and indent == stack[-1][0] and tag != stack[-1][1]:
            out.append(f"</li></{stack.pop()[1]}>")
        if stack and indent == stack[-1][0]:
            out.append("</li>")
        else:
            start = f' start="{item["start"]}"' if item["start"] != 1 else ""
            out.append(f"<{tag}{start}>")
            stack.append((indent, tag))
        out.append(f"<li>{inline(item['text'])}")
    while stack:
        out.append(f"</li></{stack.pop()[1]}>")
    return "".join(out)


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def stamp():
    """(short hash, date) of the last commit that changed a rule file, or None if that is not known."""
    # A pattern, not the current file names, so that a commit that deletes or renames a rule counts.
    paths = [":(glob)instructions/*.md", *(f":(exclude)instructions/{name}" for name in sorted(NOT_RULES))]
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


def build(page, restamp):
    names = sorted(p.name for p in RULES_DIR.glob("*.md") if p.name not in NOT_RULES)
    cards = [m["file"] for m in BLOCK.finditer(page)]
    if sorted(cards) != names:
        missing = ", ".join(sorted(set(names) - set(cards))) or "none"
        extra = ", ".join(sorted(set(cards) - set(names))) or "none"
        sys.exit("error: docs/rules.html must have one card for each rule file. "
                 f"Rule files with no card: {missing}. Cards with no rule file: {extra}. "
                 "Add or remove the card in the page, then run this script again.")
    if len(IN_COMMENT.findall(page)) != 1 or len(IN_FOOTER.findall(page)) != 1:
        sys.exit("error: the commit stamp is not where this script expects it in docs/rules.html.")

    page = BLOCK.sub(lambda m: m["open"] + render(RULES_DIR / m["file"]) + m["close"], page)

    found = stamp() if restamp else None
    if found:
        commit, date = found
        page = IN_COMMENT.sub(rf"\g<1>{commit}", page)
        page = IN_FOOTER.sub(rf"\g<1>{commit}\g<2>{date}\g<3>", page)
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if the rule text is out of date")
    args = parser.parse_args()

    old = PAGE.read_text(encoding="utf-8")
    new = build(old, restamp=not args.check)
    if new == old:
        print("docs/rules.html is up to date.")
        return 0
    if args.check:
        print("The rule text in docs/rules.html is out of date. Run scripts/build-rules-page.")
        return 1
    PAGE.write_bytes(new.encode("utf-8"))
    print("docs/rules.html rebuilt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
