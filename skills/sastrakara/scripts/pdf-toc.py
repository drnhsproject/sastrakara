#!/usr/bin/env python3
"""pdf-toc.py: give the PDF's table of contents page numbers, like the DOCX has.

Usage:
  pdf-toc.py prepare <in.html> <out.html> [--native]
      Leaves the Technical Appendix (and everything after its heading) unnumbered and
      adds a page-number slot to every table-of-contents entry. Prints the number of
      entries. --native: the print engine fills the slots itself (WeasyPrint CSS).
  pdf-toc.py pages <file.pdf>
      Prints a JSON object {heading-id: page} read from the PDF's named destinations.
      Reads the plain PDF layout that Chrome and Edge write; exits 3 if it is not found.
  pdf-toc.py fill <in.html> <pages.json> <out.html>
      Writes the page numbers into the slots; a slot with no known page is emptied.
      Prints how many slots were filled.

Standard library only.
"""
import html
import json
import re
import sys

APPENDIX = ("technical appendix", "lampiran teknis")
SLOT = '<span class="toc-page"{attr}>{text}</span>'


def prepare(text, native):
    # Everything from the appendix heading on is unnumbered, like in the DOCX.
    start = None
    for match in re.finditer(r'<h1\b[^>]*>(.*?)</h1>', text, re.S):
        inner = re.sub(r'<span\s+class="header-section-number">[^<]*</span>', "", match.group(1))
        plain = html.unescape(re.sub(r"<[^>]+>", "", inner)).strip().lower()
        if plain in APPENDIX:
            start = match.start()
            break
    appendix_ids = set()
    if start is not None:
        tail = text[start:]
        for match in re.finditer(r'<h[1-6]\b[^>]*\bid="([^"]+)"', tail):
            appendix_ids.add(match.group(1))
        tail = re.sub(r'<span\s+class="header-section-number">[^<]*</span>\s*', "", tail)
        tail = re.sub(r' data-number="[^"]*"', "", tail)
        text = text[:start] + tail

    count = 0

    def entry(match):
        nonlocal count
        anchor, target, title = match.group(1), match.group(2), match.group(3)
        if target in appendix_ids:
            title = re.sub(r'<span\s+class="toc-section-number">[^<]*</span>\s*', "", title)
        count += 1
        attr = f' data-href="#{target}"'
        slot = SLOT.format(attr=attr, text="" if native else "00")
        return f'{anchor}<span class="toc-text">{title}</span><span class="toc-fill"></span>{slot}</a>'

    text = re.sub(r'(<a href="#([^"]+)" id="toc-[^"]*">)(.*?)</a>', entry, text, flags=re.S)
    if native and count:
        style = ("<style>.toc-page::after{content: target-counter(attr(data-href), page);}</style>")
        text = text.replace("</head>", style + "</head>", 1)
    return text, count


def page_of_destinations(data):
    """Map each named destination to its 1-based page number."""
    pages_object = re.search(rb"/Type\s*/Pages\b.*?/Kids\s*\[(.*?)\]", data, re.S)
    if not pages_object:
        raise ValueError("no page list found")
    objects = {int(n): body for n, body in re.findall(rb"(?m)^(\d+) 0 obj\s*(.*?)\s*endobj", data, re.S)}

    order = []

    def walk(kids):
        for number in re.findall(rb"(\d+) 0 R", kids):
            body = objects.get(int(number), b"")
            if re.search(rb"/Type\s*/Pages\b", body):
                nested = re.search(rb"/Kids\s*\[(.*?)\]", body, re.S)
                walk(nested.group(1) if nested else b"")
            else:
                order.append(int(number))

    root = None
    for number, body in objects.items():
        if re.search(rb"/Type\s*/Pages\b", body) and b"/Parent" not in body:
            root = body
    walk(re.search(rb"/Kids\s*\[(.*?)\]", root or pages_object.group(0), re.S).group(1))
    index = {number: position + 1 for position, number in enumerate(order)}

    result = {}
    for name, number in re.findall(rb"/([^\s/\[\]<>()]+)\s*\[\s*(\d+) 0 R\s*/XYZ", data):
        decoded = re.sub(rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m.group(1), 16)]), name)
        if int(number) in index:
            result[decoded.decode("utf8", "replace")] = index[int(number)]
    if not result:
        raise ValueError("no named destinations found")
    return result


def fill(text, pages):
    filled = 0

    def slot(match):
        nonlocal filled
        target = match.group(1)[1:]
        if target not in pages:
            return f'<span class="toc-page" data-href="{match.group(1)}"></span>'
        filled += 1
        return f'<span class="toc-page" data-href="{match.group(1)}">{pages[target]}</span>'

    text = re.sub(r'<span class="toc-page" data-href="([^"]*)">[^<]*</span>', slot, text)
    return text, filled


def main():
    args = sys.argv[1:]
    try:
        if args[:1] == ["prepare"] and len(args) in (3, 4):
            text, count = prepare(open(args[1], encoding="utf8").read(), "--native" in args[3:])
            open(args[2], "w", encoding="utf8").write(text)
            print(count)
        elif args[:1] == ["pages"] and len(args) == 2:
            try:
                print(json.dumps(page_of_destinations(open(args[1], "rb").read())))
            except ValueError as error:
                print(f"✗ {error}", file=sys.stderr)
                sys.exit(3)
        elif args[:1] == ["fill"] and len(args) == 4:
            text, filled = fill(open(args[1], encoding="utf8").read(), json.load(open(args[2])))
            open(args[3], "w", encoding="utf8").write(text)
            print(filled)
        else:
            sys.exit("✗ Usage: pdf-toc.py prepare|pages|fill ... (see the file header)")
    except OSError as error:
        sys.exit(f"✗ {error}")


main()
