#!/usr/bin/env python3
"""check-toc.py: verify that every DOCX Table of Contents entry shows a valid page number.

Usage: check-toc.py <file.docx>

Exit 0: every TOC entry links to an existing bookmark, carries a positive integer page
number, and numbers never go down (or the document has no Heading 1 or 2 entries).
Exit 1: at least one TOC defect was found. Exit 2: usage error or unreadable DOCX.
Standard library only.
"""
import os
import re
import sys
import zipfile


def main():
    if len(sys.argv) != 2:
        print("Usage: check-toc.py <file.docx>", file=sys.stderr)
        sys.exit(2)
    path = sys.argv[1]
    if not (os.path.isfile(path) and path.lower().endswith(".docx")):
        print(f"✗ not a .docx file: {path}", file=sys.stderr)
        sys.exit(2)
    try:
        with zipfile.ZipFile(path) as archive:
            document = archive.read("word/document.xml").decode("utf8")
    except (zipfile.BadZipFile, KeyError, UnicodeDecodeError) as exc:
        print(f"✗ invalid DOCX ({path}): {exc}", file=sys.stderr)
        sys.exit(2)

    headings = re.findall(r'<w:pStyle w:val="Heading[12]"\s*/>', document)
    if not headings:
        print(f"SKIP {path}: no Heading 1 or 2 entries")
        sys.exit(0)

    bookmarks = set(re.findall(r'<w:bookmarkStart [^>]*w:name="([^"]+)"', document))
    problems = []
    numbers = []
    total_matches = 0

    for match in re.finditer(r"PAGEREF (\S+) \\h </w:instrText>", document):
        total_matches += 1
        name = match.group(1)
        end = document.find('w:fldCharType="end"', match.end())
        if end == -1:
            problems.append(f"{name}: unterminated PAGEREF field")
            continue
        result = re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", document[match.end():end], re.S)
        text = "".join(result).strip()
        if name not in bookmarks:
            problems.append(f"{name}: no bookmark with this name, the entry links nowhere")
        if not text.isdigit() or int(text) <= 0:
            problems.append(f"{name}: page number is empty or not a positive integer ({text!r})")
        else:
            numbers.append(int(text))

    if total_matches == 0:
        problems.append("no TOC entry with a page number field found")
    elif total_matches != len(headings):
        problems.append(f"expected {len(headings)} TOC entries for Heading 1/2, found {total_matches}")

    for earlier, later in zip(numbers, numbers[1:]):
        if later < earlier:
            problems.append(f"page numbers go down ({earlier} then {later})")
            break

    if problems:
        print(f"FAIL {path}")
        for problem in problems:
            print(f"  {problem}")
        sys.exit(1)

    print(
        f"OK {path}: {len(numbers)} TOC entries, pages {numbers[0]}-{numbers[-1]} "
        "(estimated; Word refreshes on open)"
    )


main()
