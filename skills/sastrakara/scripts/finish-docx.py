#!/usr/bin/env python3
"""finish-docx.py: add to a pandoc DOCX cover, numbered headings/TOC, image fit, and code-block box.

Usage: finish-docx.py <pandoc.docx> <source.md> <output.docx> [--template <file.docx>]

  * Cover page. Title and subtitle stay as pandoc wrote them (so they follow the
    template's Title and Subtitle styles). The author and date lines are replaced by
    the organisation, the recipient and a small version table, then a page break.
    Set `cover: false` in the front matter to keep pandoc's plain title block.
  * Section numbering. Level 1 to 3 headings get hierarchical decimal numbers
    (`1`, `1.1`, `1.1.1`), excluding the Technical Appendix and its subheadings.
  * Table of contents. pandoc writes an empty field that only Word can fill. This
    script writes the entries itself, each one a link to its heading with an
    estimated page number (standard library only) so the list is readable in any
    viewer. Word refreshes the exact page numbers when the file is opened.
  * Image fit. Embedded images are checked and oversized ones are scaled down
    proportionally to fit within the template's printable text width and height.
  * Code blocks. Fenced code blocks (`SourceCode`) get a light-grey shaded,
    thin-bordered, single-spaced Consolas 9 pt box (preserving syntax token colors
    and leaving inline code plain) unless `--template` already defines `SourceCode`.

Everything else (fonts, colours, headings, tables, header, footer, paper size) comes
from the reference template pandoc was given. Standard library only.

Front-matter keys read here: title, subtitle, author, date, lang, organization,
prepared_for, version, status, reviewer, cover.
"""
import argparse
import importlib.util
import os
import posixpath
import re
import sys
import zipfile
from html import escape, unescape


def _load_image_parser():
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "check-images.py")
    spec = importlib.util.spec_from_file_location("check_images", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.parse_image_dimensions


parse_image_dimensions = _load_image_parser()

LABELS = {
    "id": {
        "version": "Versi",
        "date": "Tanggal",
        "status": "Status",
        "author": "Disusun oleh",
        "reviewer": "Diperiksa oleh",
        "prepared_for": "Untuk",
        "draft": "Draf",
    },
    "en": {
        "version": "Version",
        "date": "Date",
        "status": "Status",
        "author": "Prepared by",
        "reviewer": "Reviewed by",
        "prepared_for": "Prepared for",
        "draft": "Draft",
    },
}
ALIASES = {"organisation": "organization"}


def read_front_matter(path):
    with open(path, encoding="utf8") as handle:
        text = handle.read().replace("\r\n", "\n")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    meta = {}
    if match:
        for line in match.group(1).splitlines():
            pair = re.match(r'^([A-Za-z_-]+):\s*["\']?(.*?)["\']?\s*$', line)
            if pair:
                key = pair.group(1).lower().replace("-", "_")
                meta.setdefault(ALIASES.get(key, key), pair.group(2))
    return meta


def paragraph(text, style="", properties="", run_properties=""):
    style_tag = f'<w:pStyle w:val="{style}"/>' if style else ""
    return (
        f"<w:p><w:pPr>{style_tag}{properties}</w:pPr><w:r><w:rPr>{run_properties}</w:rPr>"
        f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
    )


PAGE_BREAK = '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
TITLE_BLOCK = r'<w:p>\s*<w:pPr>\s*<w:pStyle w:val="(?:%s)"\s*/>.*?</w:p>'


def version_table(meta, labels):
    columns = [
        (labels["version"], meta.get("version") or "1.0"),
        (labels["date"], meta.get("date", "")),
        (labels["status"], meta.get("status") or labels["draft"]),
        (labels["author"], meta.get("author", "")),
        (labels["reviewer"], meta.get("reviewer", "")),
    ]
    columns = [(label, value) for label, value in columns if value]

    def row(values, header):
        properties = '<w:trPr><w:tblHeader w:val="on"/></w:trPr>' if header else ""
        bold = "<w:b/><w:bCs/>" if header else ""
        cells = "".join(
            "<w:tc><w:tcPr/>" + paragraph(value, "Compact", '<w:jc w:val="center"/>', bold) + "</w:tc>"
            for value in values
        )
        return f"<w:tr>{properties}{cells}</w:tr>"

    return (
        '<w:tbl><w:tblPr><w:tblStyle w:val="Table"/><w:tblW w:type="pct" w:w="5000"/>'
        '<w:jc w:val="center"/><w:tblLook w:firstRow="1" w:lastRow="0" w:firstColumn="0" '
        'w:lastColumn="0" w:noHBand="0" w:noVBand="0" w:val="0020"/></w:tblPr>'
        + row([label for label, _ in columns], True)
        + row([value for _, value in columns], False)
        + "</w:tbl>"
    )


def build_cover(document, meta, labels):
    """Replace pandoc's author and date lines with the cover block."""
    document = re.sub(TITLE_BLOCK % "Author|Date", "", document, flags=re.S)
    block = list(re.finditer(TITLE_BLOCK % "Title|Subtitle", document, re.S))
    if not block:
        sys.exit("✗ pandoc wrote no title paragraph; is `title` set in the front matter?")
    lines = []
    if meta.get("organization"):
        lines.append(paragraph(meta["organization"], "Author"))
    if meta.get("prepared_for"):
        lines.append(paragraph(f'{labels["prepared_for"]}: {meta["prepared_for"]}', "Author"))
    spacer = '<w:p><w:pPr><w:spacing w:before="1200" w:after="0"/></w:pPr></w:p>'
    cover = "".join(lines) + spacer + version_table(meta, labels) + PAGE_BREAK
    end = block[-1].end()
    return document[:end] + cover + document[end:]


AVERAGE_CHARACTER_WIDTH = 0.475  # of the font size, Calibri running text
WRAP_EFFICIENCY = 0.96  # words are not split mid-word, so lines fill a little less
LINE_HEIGHT_FACTOR = 1.22  # Calibri single line spacing
DEFAULT_LINE_SPACING = 1.2
LIST_INDENT_POINTS = 28
TABLE_CELL_PADDING_POINTS = 8.5  # 80 twips top and bottom plus the border
TABLE_MINIMUM_COLUMN_WEIGHT = 6
TABLE_MAXIMUM_COLUMN_WEIGHT = 46


def text_width(document):
    """Printable width in twentieths of a point, for the right-aligned page numbers."""
    size = re.search(r'<w:pgSz[^>]*\bw:w="(\d+)"', document)
    margins = re.search(r"<w:pgMar[^>]*>", document)
    if not size or not margins:
        return 9026
    left = re.search(r'w:left="(\d+)"', margins.group(0))
    right = re.search(r'w:right="(\d+)"', margins.group(0))
    if not left or not right:
        return 9026
    return int(size.group(1)) - int(left.group(1)) - int(right.group(1))


def read_page_geometry(document):
    """Printable text width and height in points from page size and margins."""
    size = re.search(r"<w:pgSz\b[^>]*>", document)
    w_match = re.search(r'\bw:w="(\d+)"', size.group(0)) if size else None
    h_match = re.search(r'\bw:h="(\d+)"', size.group(0)) if size else None
    width = int(w_match.group(1)) if w_match else 11906
    height = int(h_match.group(1)) if h_match else 16838
    margins = re.search(r"<w:pgMar\b[^>]*>", document)

    def margin(name, default):
        found = re.search(rf'\bw:{name}="(\d+)"', margins.group(0)) if margins else None
        return int(found.group(1)) if found else default

    usable_width = (width - margin("left", 1440) - margin("right", 1440)) / 20
    usable_height = (height - margin("top", 1440) - margin("bottom", 1440)) / 20
    return max(72.0, usable_width), max(72.0, usable_height)


def doc_defaults(styles):
    """Return (default_font_size_pt, line_spacing_multiplier) from word/styles.xml."""
    block_match = re.search(r"<w:docDefaults>.*?</w:docDefaults>", styles, re.S)
    block = block_match.group(0) if block_match else ""
    sz = re.search(r'<w:sz\b[^>]*\bw:val="(\d+)"', block)
    default_size = int(sz.group(1)) / 2 if sz else 11.0
    spacing = re.search(r"<w:spacing\b[^>]*>", block)
    line_spacing = DEFAULT_LINE_SPACING
    if spacing:
        line_attr = re.search(r'\bw:line="(\d+)"', spacing.group(0))
        rule_attr = re.search(r'\bw:lineRule="([^"]+)"', spacing.group(0))
        if line_attr and (not rule_attr or rule_attr.group(1) == "auto"):
            line_spacing = int(line_attr.group(1)) / 240
    return default_size, line_spacing


def style_spacing(styles, style_id, default_before, default_after, default_size):
    """Read before/after spacing and font size in points for a named paragraph style."""
    found = re.search(rf'<w:style [^>]*w:styleId="{re.escape(style_id)}".*?</w:style>', styles, re.S)
    block = found.group(0) if found else ""
    before = re.search(r'<w:spacing[^>]*\bw:before="(\d+)"', block)
    after = re.search(r'<w:spacing[^>]*\bw:after="(\d+)"', block)
    size = re.search(r'<w:sz\b[^>]*\bw:val="(\d+)"', block)
    return (
        int(before.group(1)) / 20 if before else default_before,
        int(after.group(1)) / 20 if after else default_after,
        int(size.group(1)) / 2 if size else default_size,
    )


def visible_text(block):
    return unescape("".join(re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", block, re.S)))


def wrapped_lines(character_count, font_size, width, character_width=AVERAGE_CHARACTER_WIDTH):
    characters_per_line = max(1, int(width * WRAP_EFFICIENCY / (font_size * character_width)))
    return max(1, -(-character_count // characters_per_line))


def paragraph_metrics(block, width, styles, default_size, line_spacing):
    """Return (height, space_before, space_after, line_height, line_count, keep_with_next)."""
    heading = re.search(r'<w:pStyle w:val="Heading([12])"', block)
    pstyle = re.search(r'<w:pStyle w:val="([^"]+)"', block)
    style_name = pstyle.group(1) if pstyle else ""
    if heading:
        lvl = heading.group(1)
        before, after, size = style_spacing(
            styles, f"Heading{lvl}", 18 if lvl == "1" else 8, 4, 20 if lvl == "1" else 16
        )
    else:
        lookup_style = "BodyText" if style_name == "FirstParagraph" else style_name
        st_before, st_after, st_size = (
            style_spacing(styles, lookup_style, 0, 8, default_size)
            if lookup_style
            else (0, 8, default_size)
        )
        spacing_before = re.search(r'<w:spacing[^>]*\bw:before="(\d+)"', block)
        spacing_after = re.search(r'<w:spacing[^>]*\bw:after="(\d+)"', block)
        run_size = re.search(r'<w:sz\b[^>]*\bw:val="(\d+)"', block)
        before = int(spacing_before.group(1)) / 20 if spacing_before else st_before
        after = int(spacing_after.group(1)) / 20 if spacing_after else st_after
        size = int(run_size.group(1)) / 2 if run_size else st_size
    line_height = size * LINE_HEIGHT_FACTOR * line_spacing
    keep_next = bool(heading) or bool(
        re.search(r'<w:keepNext(?:\s+w:val="(?:1|true|on)")?\s*/>', block)
    )
    drawing = re.search(r'<wp:extent cx="\d+" cy="(\d+)"', block)
    if drawing:
        return int(drawing.group(1)) / 12700, before, after, line_height, 1, keep_next
    if style_name == "SourceCode":
        code_line_height = 9 * LINE_HEIGHT_FACTOR
        segments = re.split(r"<w:br\s*/>", block)
        lines = sum(
            wrapped_lines(len(visible_text(segment)), 9, max(20.0, width - 14), character_width=0.55)
            for segment in segments
        )
        return lines * code_line_height + 10, before, after, code_line_height, lines, keep_next
    usable = max(20.0, width - (LIST_INDENT_POINTS if "<w:numPr>" in block else 0))
    lines = wrapped_lines(len(visible_text(block)), size, usable)
    return lines * line_height, before, after, line_height, lines, keep_next


def table_rows(block, width, line_spacing):
    """Return (row heights, header height) for one table, columns sized by content."""
    rows = re.findall(r"<w:tr>.*?</w:tr>", block, re.S)
    cells = [re.findall(r"<w:tc>.*?</w:tc>", row, re.S) for row in rows]
    columns = max((len(row) for row in cells), default=1)
    weights = [TABLE_MINIMUM_COLUMN_WEIGHT] * columns
    for row in cells:
        for index, cell in enumerate(row):
            longest = max((len(word) for word in visible_text(cell).split()), default=0)
            weights[index] = max(weights[index], min(TABLE_MAXIMUM_COLUMN_WEIGHT, longest + 4))
    total = sum(weights)
    heights = []
    for row in cells:
        tallest = 1
        for index, cell in enumerate(row):
            size_match = re.search(r'<w:sz\b[^>]*\bw:val="(\d+)"', cell)
            size = int(size_match.group(1)) / 2 if size_match else 10
            column_width = max(20.0, width * weights[index] / total - 10)
            lines = sum(
                wrapped_lines(len(visible_text(p)), size, column_width)
                for p in (re.findall(r"<w:p>.*?</w:p>", cell, re.S) or [cell])
            )
            tallest = max(tallest, lines * size * LINE_HEIGHT_FACTOR * line_spacing)
        heights.append(tallest + TABLE_CELL_PADDING_POINTS)
    has_header = bool(rows) and "<w:tblHeader" in rows[0]
    return heights, (heights[0] if has_header else 0)


def estimate_heading_pages(document, entry_count, styles, has_cover=True):
    """Estimated page number of each Heading 1/2 in document order."""
    usable_width, page_height = read_page_geometry(document)
    default_size, line_spacing = doc_defaults(styles)
    sdt_start = document.find("<w:sdt>")
    sdt_end = document.find("</w:sdt>")
    body = document[sdt_end + len("</w:sdt>"):] if sdt_end >= 0 else document
    blocks = re.findall(r"<w:tbl>.*?</w:tbl>|<w:p>.*?</w:p>", body, re.S)
    contents_height = 54 + entry_count * 16.0
    if has_cover:
        toc_pages = max(1, -(-int(contents_height) // int(page_height)))
        page = 1 + toc_pages + 1  # cover, contents, then body
    else:
        pre_toc = document[:sdt_start] if sdt_start >= 0 else ""
        pre_blocks = re.findall(r"<w:tbl>.*?</w:tbl>|<w:p>.*?</w:p>", pre_toc, re.S)
        pre_toc_height = 0.0
        for block in pre_blocks:
            if block.startswith("<w:tbl>"):
                heights, _ = table_rows(block, usable_width, line_spacing)
                pre_toc_height += sum(heights) + 6
            else:
                h, bef, aft, _, _, _ = paragraph_metrics(
                    block, usable_width, styles, default_size, line_spacing
                )
                pre_toc_height += (bef if pre_toc_height > 0 else 0) + h + aft
        toc_pages = max(1, -(-int(pre_toc_height + contents_height) // int(page_height)))
        page = toc_pages + 1
    position = 0.0
    pages = []
    index = 0
    while index < len(blocks):
        block = blocks[index]
        index += 1
        if block.startswith("<w:tbl>"):
            rows = re.findall(r"<w:tr>.*?</w:tr>", block, re.S)
            heights, header = table_rows(block, usable_width, line_spacing)
            for row_xml, height in zip(rows, heights):
                if position + height > page_height and position > 0:
                    page += 1
                    position = header
                for _ in re.findall(
                    r'<w:p>\s*<w:pPr>\s*<w:pStyle w:val="Heading[12]"\s*/>.*?</w:p>',
                    row_xml,
                    re.S,
                ):
                    pages.append(page)
                position += height
            position += 6
            continue
        height, before, after, line_height, lines, keep_next = paragraph_metrics(
            block, usable_width, styles, default_size, line_spacing
        )
        if position == 0:
            before = 0  # space before is dropped at the top of a page
        needed = before + height + after
        if keep_next and index < len(blocks) and not blocks[index].startswith("<w:tbl>"):
            next_height, next_before, _, _, _, _ = paragraph_metrics(
                blocks[index], usable_width, styles, default_size, line_spacing
            )
            needed += next_before + min(next_height, 2 * line_height)
        if position + needed > page_height and position > 0:
            fits = int((page_height - position - before) // line_height)
            if lines >= 4 and fits >= 2 and lines - fits >= 2 and not keep_next:
                page += 1
                position = (lines - fits) * line_height + after  # widow control: 2 lines minimum each side
                if re.search(r'<w:pStyle w:val="Heading[12]"', block):
                    pages.append(page - 1)
                continue
            page += 1
            position = 0.0
            before = 0
        if re.search(r'<w:pStyle w:val="Heading[12]"', block):
            pages.append(page)
        position += before + height + after
        if 'w:type="page"' in block:
            page += 1
            position = 0.0
    return pages


APPENDIX_TITLES = {"lampiran teknis", "technical appendix"}


def number_headings(document):
    """Prepend decimal numbers (1, 1.1, 1.1.1) to Heading1-Heading3 except Technical Appendix."""
    counts = [0, 0, 0]
    in_appendix = False
    appendix_level = None

    def rewrite(match):
        nonlocal in_appendix, appendix_level
        level = int(match.group(1))
        block = match.group(0)
        title = visible_text(block).strip().lower()
        if in_appendix and appendix_level is not None and level <= appendix_level:
            in_appendix = False
            appendix_level = None
        if title in APPENDIX_TITLES:
            in_appendix = True
            appendix_level = level
            return block
        if in_appendix or level > 3:
            return block
        if level == 1:
            counts[0] += 1
            counts[1] = 0
            counts[2] = 0
            prefix = f"{counts[0]} "
        elif level == 2:
            if counts[0] == 0:
                counts[0] = 1
            counts[1] += 1
            counts[2] = 0
            prefix = f"{counts[0]}.{counts[1]} "
        else:
            if counts[0] == 0:
                counts[0] = 1
            if counts[1] == 0:
                counts[1] = 1
            counts[2] += 1
            prefix = f"{counts[0]}.{counts[1]}.{counts[2]} "
        run = f'<w:r><w:t xml:space="preserve">{prefix}</w:t></w:r>'
        return re.sub(r"(</w:pPr>)", r"\1" + run, block, count=1)

    return re.sub(
        r'<w:p>\s*<w:pPr>\s*<w:pStyle w:val="Heading([1-6])"\s*/>.*?</w:p>',
        rewrite,
        document,
        flags=re.S,
    )


def read_image_rels(parts):
    """Map relationship IDs in word/_rels/document.xml.rels to ZIP member paths."""
    rels_bytes = parts.get("word/_rels/document.xml.rels")
    if not rels_bytes:
        return {}
    rels_xml = rels_bytes.decode("utf8")
    mapping = {}
    for tag in re.findall(r"<Relationship\b[^>]*>", rels_xml):
        rid = re.search(r'\bId="([^"]+)"', tag)
        target = re.search(r'\bTarget="([^"]+)"', tag)
        if rid and target:
            resolved = posixpath.normpath(posixpath.join("word", target.group(1)))
            mapping[rid.group(1)] = resolved
    return mapping


def fit_images(document, parts):
    """Validate embedded images and clamp oversized extents proportionally to printable bounds."""
    usable_width, usable_height = read_page_geometry(document)
    max_cx = int(usable_width * 12700)
    max_cy = int(usable_height * 12700)
    rels = read_image_rels(parts)
    dims_cache = {}

    def scale_drawing(match):
        block = match.group(0)
        embed = re.search(r'\br:embed="([^"]+)"', block)
        if not embed:
            return block
        media_path = rels.get(embed.group(1))
        if not media_path or media_path not in parts:
            return block
        if media_path not in dims_cache:
            try:
                dims_cache[media_path] = parse_image_dimensions(parts[media_path])
            except ValueError as exc:
                sys.exit(f"✗ Corrupted or unreadable embedded image ({media_path}): {exc}")
        px_w, px_h = dims_cache[media_path]
        extent = re.search(r"<wp:extent\b[^>]*>", block)
        cx_m = re.search(r'\bcx="(\d+)"', extent.group(0)) if extent else None
        cy_m = re.search(r'\bcy="(\d+)"', extent.group(0)) if extent else None
        cx = int(cx_m.group(1)) if cx_m else round(px_w * 914400 / 96)
        cy = int(cy_m.group(1)) if cy_m else round(px_h * 914400 / 96)
        if cx <= 0 or cy <= 0:
            cx = round(px_w * 914400 / 96)
            cy = round(px_h * 914400 / 96)
        new_cx = cx
        new_cy = max(1, round(cx * px_h / px_w))
        if new_cx > max_cx:
            scale = max_cx / new_cx
            new_cx = max_cx
            new_cy = max(1, round(new_cy * scale))
        if new_cy > max_cy:
            scale = max_cy / new_cy
            new_cy = max_cy
            new_cx = max(1, round(new_cx * scale))
        block = re.sub(
            r"<wp:extent\b[^>]*/>",
            f'<wp:extent cx="{new_cx}" cy="{new_cy}" />',
            block,
            count=1,
        )
        block = re.sub(
            r"(<a:xfrm\b[^>]*>.*?)<a:ext\b[^>]*/>",
            rf'\1<a:ext cx="{new_cx}" cy="{new_cy}" />',
            block,
            count=1,
            flags=re.S,
        )
        return block

    return re.sub(r"<w:drawing>.*?</w:drawing>", scale_drawing, document, flags=re.S)


def build_table_of_contents(document, styles="", has_cover=True):
    """Bookmark every Heading 1/2 and replace pandoc's empty TOC field with real entries."""
    if "<w:sdt>" not in document:
        return document
    entries = []

    def bookmark(match):
        level, block = match.group(1), match.group(0)
        text = "".join(re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", block, re.S)).strip()
        name = f"_Toc9{len(entries):05d}"
        identifier = 90000 + len(entries)
        entries.append((int(level), text, name))
        start = f'<w:bookmarkStart w:id="{identifier}" w:name="{name}"/>'
        end = f'<w:bookmarkEnd w:id="{identifier}"/>'
        block = re.sub(r"(</w:pPr>)", r"\1" + start, block, count=1)
        return block.replace("</w:p>", end + "</w:p>")

    document = re.sub(
        r'<w:p>\s*<w:pPr>\s*<w:pStyle w:val="Heading([12])"\s*/>.*?</w:p>',
        bookmark,
        document,
        flags=re.S,
    )
    if not entries:
        return document

    pages = estimate_heading_pages(document, len(entries), styles, has_cover=has_cover)
    if len(pages) != len(entries):
        pages = [""] * len(entries)

    tab = f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{text_width(document)}"/></w:tabs>'
    paragraphs = []
    for index, (level, text, name) in enumerate(entries):
        indent = '<w:ind w:left="240"/>' if level == 2 else ""
        run = "<w:rPr/>" if level == 2 else "<w:rPr><w:b/></w:rPr>"
        lead = (
            '<w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>'
            '<w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            if index == 0
            else ""
        )
        tail = '<w:r><w:fldChar w:fldCharType="end"/></w:r>' if index == len(entries) - 1 else ""
        cached = f"<w:r>{run}<w:t>{pages[index]}</w:t></w:r>" if pages[index] != "" else ""
        page_number = (
            f'<w:r>{run}<w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r>{run}<w:instrText xml:space="preserve"> PAGEREF {name} \\h </w:instrText></w:r>'
            f'<w:r>{run}<w:fldChar w:fldCharType="separate"/></w:r>'
            f"{cached}"
            f'<w:r>{run}<w:fldChar w:fldCharType="end"/></w:r>'
        )
        paragraphs.append(
            f'<w:p><w:pPr>{tab}<w:spacing w:after="60"/>{indent}</w:pPr>{lead}'
            f'<w:hyperlink w:anchor="{name}" w:history="1">'
            f'<w:r>{run}<w:t xml:space="preserve">{text}</w:t></w:r><w:r>{run}<w:tab/></w:r>'
            f"{page_number}</w:hyperlink>{tail}</w:p>"
        )

    heading = re.search(r"<w:sdtContent>\s*(<w:p>.*?</w:p>)", document, re.S)
    sdt = (
        '<w:sdt><w:sdtPr><w:docPartObj><w:docPartGallery w:val="Table of Contents"/>'
        "<w:docPartUnique/></w:docPartObj></w:sdtPr><w:sdtContent>"
        + (heading.group(1) if heading else "")
        + "".join(paragraphs)
        + "</w:sdtContent></w:sdt>"
        + PAGE_BREAK
    )
    return re.sub(r"<w:sdt>.*?</w:sdt>", lambda _: sdt, document, count=1, flags=re.S)


CODE_FONT = '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas" w:eastAsia="Consolas"/>'
CODE_BLOCK_RUN = CODE_FONT + '<w:sz w:val="18"/><w:szCs w:val="18"/>'
CODE_BLOCK_PPR = (
    '<w:pStyle w:val="SourceCode"/>'
    + "<w:pBdr>"
    + "".join(
        f'<w:{side} w:val="single" w:sz="4" w:space="4" w:color="BFBFBF"/>'
        for side in ("top", "left", "bottom", "right")
    )
    + "</w:pBdr>"
    + '<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
    + '<w:spacing w:before="60" w:after="200" w:line="240" w:lineRule="auto"/>'
    + '<w:ind w:left="140" w:right="140"/><w:jc w:val="left"/>'
)


def template_defines_source_code(template_path):
    """True when the reference template already defines a SourceCode paragraph style."""
    if not template_path:
        return False
    with zipfile.ZipFile(template_path) as archive:
        if "word/styles.xml" not in archive.namelist():
            return False
        styles = archive.read("word/styles.xml").decode("utf8")
    return bool(re.search(r'<w:style\b[^>]*\bw:styleId="SourceCode"', styles))


def style_code_blocks(document):
    """Style fenced code blocks as a shaded Consolas 9 pt box, keeping SourceCode pStyle and syntax tokens."""

    def block(match):
        text = re.sub(
            r"<w:pPr>.*?</w:pPr>",
            f"<w:pPr>{CODE_BLOCK_PPR}</w:pPr>",
            match.group(0),
            count=1,
            flags=re.S,
        )
        text = re.sub(
            r"(<w:rPr>\s*(?:<w:rStyle [^>]*/>)?)",
            lambda found: found.group(1) + CODE_BLOCK_RUN,
            text,
        )
        return re.sub(r"<w:r>(?!\s*<w:rPr>)", f"<w:r><w:rPr>{CODE_BLOCK_RUN}</w:rPr>", text)

    return re.sub(
        r'<w:p>\s*<w:pPr>\s*<w:pStyle w:val="SourceCode"\s*/>.*?</w:p>',
        block,
        document,
        flags=re.S,
    )


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("pandoc", nargs="?")
    parser.add_argument("source", nargs="?")
    parser.add_argument("output", nargs="?")
    parser.add_argument("--template")
    args, extra = parser.parse_known_args()
    if extra or not (args.pandoc and args.source and args.output):
        sys.exit("✗ Usage: finish-docx.py <pandoc.docx> <source.md> <output.docx> [--template <file.docx>]")
    pandoc_path, source_path, output_path = (
        os.path.realpath(arg) for arg in (args.pandoc, args.source, args.output)
    )
    if not (os.path.isfile(pandoc_path) and pandoc_path.lower().endswith(".docx")):
        sys.exit(f"✗ not a .docx file: {pandoc_path}")
    if not (os.path.isfile(source_path) and source_path.lower().endswith(".md")):
        sys.exit(f"✗ not a .md file: {source_path}")
    if not output_path.lower().endswith(".docx"):
        sys.exit(f"✗ output must end in .docx: {output_path}")
    template_path = os.path.realpath(args.template) if args.template else None
    if template_path and not (os.path.isfile(template_path) and template_path.lower().endswith(".docx")):
        sys.exit(f"✗ not a .docx template: {template_path}")
    meta = read_front_matter(source_path)
    if not meta.get("title"):
        sys.exit("✗ front matter has no title")
    language = meta.get("lang", "en").lower()[:2]
    labels = LABELS.get(language, LABELS["en"])

    with zipfile.ZipFile(pandoc_path) as source:
        parts = {name: source.read(name) for name in source.namelist()}

    document = parts["word/document.xml"].decode("utf8")
    styles = parts.get("word/styles.xml", b"").decode("utf8")
    has_cover = meta.get("cover", "true").lower() not in ("false", "no", "off")
    if has_cover:
        document = build_cover(document, meta, labels)
    if not template_defines_source_code(template_path):
        document = style_code_blocks(document)
    document = number_headings(document)
    document = fit_images(document, parts)
    document = build_table_of_contents(document, styles, has_cover=has_cover)
    parts["word/document.xml"] = document.encode("utf8")

    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as target:
        for name, data in parts.items():
            target.writestr(name, data)


main()
