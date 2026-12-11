#!/usr/bin/env python3
"""lint-slides.py: check a slide Markdown file before it is turned into a deck.

Usage: lint-slides.py <file.slides.md>

A slide starts at a `##` heading (a `#` heading is a section slide). Fails when:
  - the front matter has no `title:`
  - text appears before the first heading (a slide with no ## heading)
  - a slide has more than 6 bullets
  - a slide has more than 60 words (speaker notes in a `::: notes` block do not count;
    code in a fenced block counts as words but never as bullets)
  - the front matter is not closed, a heading is empty, or a `::: notes` block is not closed

Exit 0 ok, 1 problems found (each on its own line, with the line number), 2 usage error.
Standard library only.
"""
import re
import sys

MAX_BULLETS = 6
MAX_WORDS = 60
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")


def check(text):
    problems = []
    lines = text.replace("\r\n", "\n").lstrip("\ufeff").split("\n")
    body_start = 0
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), None)
        if end is None:
            problems.append("1: the front matter is not closed (no closing ---)")
            body_start = len(lines)
        else:
            body_start = end + 1
            titles = [re.match(r"^title:\s*(.*)$", line) for line in lines[1:end]]
            if not any(m and m.group(1).strip().strip("\"'").strip() for m in titles):
                problems.append("1: the front matter has no title")
    else:
        problems.append("1: the file has no front matter with a title")

    slide = None  # [heading line number, heading text, bullets, words]
    notes_depth = None  # None outside a notes block; otherwise the number of open inner divs
    notes_line = 0
    fence = None  # the opening marker of a code fence, e.g. "```" or "~~~"

    def close():
        if slide and slide[2] > MAX_BULLETS:
            problems.append(f"{slide[0]}: slide '{slide[1]}' has {slide[2]} bullets (at most {MAX_BULLETS})")
        if slide and slide[3] > MAX_WORDS:
            problems.append(f"{slide[0]}: slide '{slide[1]}' has {slide[3]} words (at most {MAX_WORDS})")

    loose_reported = False
    for number in range(body_start, len(lines)):
        line = lines[number]
        if notes_depth is None:
            marker = re.match(r"^\s*(`{3,}|~{3,})", line)
            if fence is None and marker:
                fence = marker.group(1)
                continue
            if fence is not None:
                if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) \
                        and not line.strip().strip(fence[0]):
                    fence = None
                elif slide is not None:
                    slide[3] += len(line.split())  # code is on the slide: words count, bullets do not
                continue
        div = re.match(r"^:{3,}\s*(.*)$", line)
        if div:
            rest = div.group(1).strip()
            if notes_depth is None:
                if re.search(r"\bnotes\b", rest):
                    notes_depth, notes_line = 0, number + 1
            elif rest:
                notes_depth += 1
            elif notes_depth == 0:
                notes_depth = None
            else:
                notes_depth -= 1
            continue
        if notes_depth is not None or not line.strip():
            continue
        heading = re.match(r"^(#{1,2})(?:\s+(.*?))?\s*#*\s*$", line)
        if heading:
            close()
            title = (heading.group(2) or "").strip()
            if not title:
                problems.append(f"{number + 1}: empty heading")
            slide = [number + 1, title, 0, 0]
            continue
        if slide is None:
            if not loose_reported:
                problems.append(f"{number + 1}: text before the first heading: this slide has no ## heading")
                loose_reported = True
            continue
        if BULLET.match(line):
            slide[2] += 1
        slide[3] += len(BULLET.sub("", line).split())
    close()
    if notes_depth is not None:
        problems.append(f"{notes_line}: unclosed ::: notes block")
    return problems


def main():
    if len(sys.argv) != 2:
        sys.exit("✗ Usage: lint-slides.py <file.slides.md>")
    try:
        with open(sys.argv[1], encoding="utf-8-sig") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError) as error:
        print(f"✗ {error}", file=sys.stderr)
        sys.exit(2)
    problems = check(text)
    for problem in problems:
        print(f"✗ {sys.argv[1]}:{problem}", file=sys.stderr)
    if problems:
        sys.exit(1)
    print(f"✓ {sys.argv[1]}")


main()
