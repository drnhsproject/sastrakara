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
from html import unescape

APPENDIX_TITLES = {"lampiran teknis", "technical appendix"}


def visible_text(xml_fragment):
    return unescape("".join(re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", xml_fragment, re.S))).strip()


def expected_toc_titles(document):
    """Return (expected_list, max_chapter) for Heading 1/2 outside TOC."""
    sdt_end = document.find("</w:sdt>")
    body = document[sdt_end + len("</w:sdt>"):] if sdt_end >= 0 else document
    counts = [0, 0]
    in_appendix = False
    appendix_level = None
    expected = []
    for match in re.finditer(
        r'<w:p>\s*<w:pPr>\s*<w:pStyle w:val="Heading([1-6])"\s*/>.*?</w:p>',
        body,
        re.S,
    ):
        level = int(match.group(1))
        text = visible_text(match.group(0))
        stripped = re.sub(r"^\d+(?:\.\d+)*\s+", "", text)
        if in_appendix and appendix_level is not None and level <= appendix_level:
            in_appendix = False
            appendix_level = None
        if stripped.lower() in APPENDIX_TITLES:
            in_appendix = True
            appendix_level = level
            if level <= 2:
                expected.append((level, text, True))
            continue
        if level > 2:
            continue
        if in_appendix:
            expected.append((level, text, True))
            continue
        if level == 1:
            counts[0] += 1
            counts[1] = 0
            prefix = f"{counts[0]} "
        else:
            if counts[0] == 0:
                counts[0] = 1
            counts[1] += 1
            prefix = f"{counts[0]}.{counts[1]} "
        expected.append((level, prefix, False))
    return expected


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
    toc_titles = []
    total_matches = 0

    sdt_match = re.search(r"<w:sdt>.*?</w:sdt>", document, re.S)
    sdt_xml = sdt_match.group(0) if sdt_match else ""
    for link in re.finditer(r'<w:hyperlink\b[^>]*>(.*?)</w:hyperlink>', sdt_xml, re.S):
        inner = link.group(1)
        before_tab = inner.split("<w:tab", 1)[0]
        toc_titles.append(visible_text(before_tab))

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

    expected = expected_toc_titles(document)
    if len(toc_titles) != len(expected):
        problems.append(f"expected {len(expected)} TOC hyperlinks, found {len(toc_titles)}")
    else:
        for title, (level, exp_val, is_appendix) in zip(toc_titles, expected):
            if is_appendix:
                if re.match(r"^(?:\d+\.\d+|\d{1,2})\s+", title):
                    problems.append(f"Technical Appendix TOC entry must stay unnumbered ({title!r})")
            elif not title.startswith(exp_val):
                problems.append(f"Heading {level} TOC entry missing prefix {exp_val!r} ({title!r})")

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
