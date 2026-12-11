#!/usr/bin/env python3
"""build-pptx-template.py: rebuild the slide templates in ../assets.

Usage: build-pptx-template.py

Takes pandoc's own default slide template and gives it four looks, written to
../assets/slide-themes/: blue (navy and blue, a bar down the left edge), sage (soft green),
teal (deep cyan and gold) and coral (warm coral and amber). The last three have rounded cards
and light line-art icons (see slide_art.py); the icons are swapped per deck by pptx-icons.py.
Layouts and placeholders are unchanged, so pandoc fills them as usual. The blue theme is
also written to ../assets/reference.pptx, the default. To use another theme, copy it to
<docs>/_template/reference.pptx. Needs pandoc. Standard library only.
"""
import importlib.util
import io
import os
import re
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.realpath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
_spec = importlib.util.spec_from_file_location("slide_art", os.path.join(HERE, "slide_art.py"))
art = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(art)
def bars(spec):
    return (
        '<p:sp><p:nvSpPr><p:cNvPr id="90" name="Accent bar"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>'
        '<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="137160" cy="5143500"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr val="' + spec["bar"] + '"/></a:solidFill>'
        '<a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody></p:sp>'
        '<p:sp><p:nvSpPr><p:cNvPr id="91" name="Title rule"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>'
        '<p:spPr><a:xfrm><a:off x="548640" y="1085850"/><a:ext cx="640080" cy="45720"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr val="' + spec["rule"] + '"/></a:solidFill>'
        '<a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody></p:sp>')


THEMES = {
    "blue": {
        "style": "bar",
        "colors": {"dk1": "1F2933", "lt1": "FFFFFF", "dk2": "1B2A41", "lt2": "EEF3F8", "accent1": "1D4E89",
                   "accent2": "F28C28", "accent3": "2A9D8F", "accent4": "7B61FF", "accent5": "E5484D",
                   "accent6": "6B7A90", "hlink": "1D4E89", "folHlink": "6B7A90"},
        "page": "bg1", "text": None, "title": "tx2", "bar": "accent1", "rule": "accent2",
        "cover_bg": "tx2", "cover_title": "bg1", "cover_sub": "bg2", "major_font": "Calibri",
    },
    "sage": {
        "style": "card",
        "colors": {"dk1": "1A1A1A", "lt1": "F4F6F2", "dk2": "1F3D2B", "lt2": "DCEBDD", "accent1": "7DBE8E",
                   "accent2": "2F6B45", "accent3": "F2B84B", "accent4": "6FA8DC", "accent5": "E57373",
                   "accent6": "7A8B80", "hlink": "2F6B45", "folHlink": "7A8B80"},
        "page": "bg1", "text": None, "title": "tx1", "rule": "accent2", "block": "accent1", "line": "accent2",
        "cover_line": "tx1", "section_bg": "accent2", "cover_bg": "bg1", "cover_title": "tx1",
        "cover_sub": "accent6", "major_font": "Arial",
    },
    "teal": {
        "style": "card",
        "colors": {"dk1": "10242E", "lt1": "F4FAFC", "dk2": "0B4F6C", "lt2": "DDEFF5", "accent1": "0E7490",
                   "accent2": "E6A817", "accent3": "67B7D1", "accent4": "F2C14E", "accent5": "D1495B",
                   "accent6": "5F7C89", "hlink": "0E7490", "folHlink": "5F7C89"},
        "page": "bg1", "text": None, "title": "tx2", "rule": "accent2", "block": "accent1", "line": "accent1",
        "cover_line": "bg1", "section_bg": "tx2", "cover_bg": "bg1", "cover_title": "tx2",
        "cover_sub": "accent6", "major_font": "Arial",
    },
    "coral": {
        "style": "card",
        "colors": {"dk1": "2B1F1A", "lt1": "FFF8F3", "dk2": "7A2E1C", "lt2": "FCE8DE", "accent1": "E8573A",
                   "accent2": "F2A65A", "accent3": "2F7D8C", "accent4": "8E5BD1", "accent5": "B83A5E",
                   "accent6": "8A6F65", "hlink": "C0391D", "folHlink": "8A6F65"},
        "page": "bg1", "text": None, "title": "tx1", "rule": "accent2", "block": "accent1", "line": "accent1",
        "cover_line": "bg1", "section_bg": "accent1", "cover_bg": "bg1", "cover_title": "tx1",
        "cover_sub": "accent6", "major_font": "Arial",
    },
}


def once(text, old, new):
    if text.count(old) != 1:
        sys.exit(f"✗ pandoc's default template changed shape; cannot find exactly one: {old[:60]}")
    return text.replace(old, new)


def shape(shape_id, name, kind, x, y, w, h, fill, alpha=None, adj=None):
    """A decorative rectangle, rounded rectangle or ellipse filled with a theme colour."""
    tint = f'<a:alpha val="{alpha}"/>' if alpha else ""
    geometry = f'<a:avLst><a:gd name="adj" fmla="val {adj}"/></a:avLst>' if adj else "<a:avLst/>"
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{name}"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            f'<a:prstGeom prst="{kind}">{geometry}</a:prstGeom>'
            f'<a:solidFill><a:schemeClr val="{fill}">{tint}</a:schemeClr></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody></p:sp>')


def card_decor(spec):
    """Content slides: a light line icon top right, a rounded card behind the text, a short rule under the title."""
    return (art.shapes("document", "corner", spec["line"], 90)
            + shape(98, "Content card", "roundRect", 457200, 1260000, 8229600, 3560000, "bg2", adj=7000)
            + shape(99, "Title rule", "rect", 548640, 1085850, 640080, 45720, spec["rule"]))


def card_cover(spec):
    """Title slide: a large rounded block on the right holding line art."""
    return (shape(80, "Cover block", "roundRect", 5000000, 360000, 3800000, 4420000, spec["block"], adj=9000)
            + art.shapes("document", "cover", spec["cover_line"], 90))


def theme(text, spec):
    for name, value in spec["colors"].items():
        pattern = rf'(<a:{name}>)<a:(?:srgbClr val="[0-9A-F]{{6}}"|sysClr val="[A-Za-z]+" lastClr="[0-9A-F]{{6}}")/>(</a:{name}>)'
        text, found = re.subn(pattern, rf'\g<1><a:srgbClr val="{value}"/>\g<2>', text)
        if found != 1:
            sys.exit(f"✗ pandoc's default template changed shape; theme colour {name} not found")
    text = once(text, '<a:majorFont><a:latin typeface="Calibri"/>', f'<a:majorFont><a:latin typeface="{spec["major_font"]}"/>')
    return text.replace('<a:clrScheme name="Office">', '<a:clrScheme name="Sastrakara">', 1)


def master(text, spec):
    decor = bars(spec) if spec["style"] == "bar" else card_decor(spec)
    text = once(text, "</p:grpSpPr><p:sp>", "</p:grpSpPr>" + decor + "<p:sp>")
    # An explicit page colour, set directly rather than through the colour map, which viewers read differently.
    text = once(text, '<p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg>',
                f'<p:bg><p:bgPr><a:solidFill><a:schemeClr val="{spec["page"]}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>')
    text = once(text, '<p:titleStyle><a:lvl1pPr algn="ctr"', '<p:titleStyle><a:lvl1pPr algn="l"')
    text = once(text, '<a:defRPr sz="3300" kern="1200"><a:solidFill><a:schemeClr val="tx1"/>',
                f'<a:defRPr sz="3200" b="1" kern="1200"><a:solidFill><a:schemeClr val="{spec["title"]}"/>')
    # Content starts a little lower so the title rule sits between title and body.
    if spec["style"] == "card":  # the title stops before the corner icon; the text sits inside the rounded card
        text = once(text, '<a:off x="457200" y="205979"/><a:ext cx="8229600" cy="857250"/>',
                    '<a:off x="548640" y="205979"/><a:ext cx="6800000" cy="857250"/>')
        text = once(text, '<a:off x="457200" y="1200151"/><a:ext cx="8229600" cy="3394472"/>',
                    '<a:off x="685800" y="1420000"/><a:ext cx="7772400" cy="3250000"/>')
    else:
        text = once(text, '<a:off x="457200" y="1200151"/><a:ext cx="8229600" cy="3394472"/>',
                    '<a:off x="548640" y="1280160"/><a:ext cx="8138160" cy="3314463"/>')
        text = once(text, '<a:off x="457200" y="205979"/><a:ext cx="8229600" cy="857250"/>',
                    '<a:off x="548640" y="205979"/><a:ext cx="8138160" cy="857250"/>')
    if spec["text"]:  # light text on a dark page: every default text colour follows
        text = text.replace('<a:schemeClr val="tx1"/>', f'<a:schemeClr val="{spec["text"]}"/>')
        text = text.replace('<a:schemeClr val="tx1">', f'<a:schemeClr val="{spec["text"]}">')
    return text


def title_layout(text, spec):
    text = once(text, 'type="title" preserve="1">', 'type="title" preserve="1" showMasterSp="0">')
    text = once(text, '<p:cSld name="Title Slide"><p:spTree>',
                f'<p:cSld name="Title Slide"><p:bg><p:bgPr><a:solidFill><a:schemeClr val="{spec["cover_bg"]}"/></a:solidFill>'
                '<a:effectLst/></p:bgPr></p:bg><p:spTree>')
    text = once(text, '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US"/><a:t>Click to edit Master title style',
                '<p:txBody><a:bodyPr anchor="b"/><a:lstStyle><a:lvl1pPr algn="l"><a:defRPr sz="4400" b="1">'
                f'<a:solidFill><a:schemeClr val="{spec["cover_title"]}"/></a:solidFill></a:defRPr></a:lvl1pPr></a:lstStyle>'
                '<a:p><a:r><a:rPr lang="en-US"/><a:t>Click to edit Master title style')
    if spec["style"] == "card":
        text = once(text, '<a:off x="685800" y="1597819"/><a:ext cx="7772400" cy="1102519"/>',
                    '<a:off x="685800" y="1250000"/><a:ext cx="4100000" cy="1850000"/>')
        text = once(text, '<a:off x="1371600" y="2914650"/><a:ext cx="6400800" cy="1314450"/>',
                    '<a:off x="685800" y="3250000"/><a:ext cx="4100000" cy="1200000"/>')
        text = once(text, "</p:grpSpPr><p:sp>", "</p:grpSpPr>" + card_cover(spec) + "<p:sp>")
    else:
        text = once(text, '<a:off x="1371600" y="2914650"/><a:ext cx="6400800" cy="1314450"/>',
                    '<a:off x="685800" y="2914650"/><a:ext cx="7772400" cy="1314450"/>')
    text = text.replace('algn="ctr"', 'algn="l"')
    text = text.replace('<a:schemeClr val="tx1"><a:tint val="75000"/></a:schemeClr>', f'<a:schemeClr val="{spec["cover_sub"]}"/>')
    return text


def section_layout(text, spec):
    """Section divider (a `#` slide): a full colour page with light text."""
    if spec["style"] != "card":
        return text
    text = once(text, 'type="secHead" preserve="1">', 'type="secHead" preserve="1" showMasterSp="0">')
    text = once(text, '<p:cSld name="Section Header"><p:spTree>',
                f'<p:cSld name="Section Header"><p:bg><p:bgPr><a:solidFill><a:schemeClr val="{spec["section_bg"]}"/></a:solidFill>'
                '<a:effectLst/></p:bgPr></p:bg><p:spTree>')
    text = once(text, "</p:grpSpPr><p:sp>", "</p:grpSpPr>" + art.shapes("document", "section", "bg1", 90) + "<p:sp>")
    text = once(text, '<a:off x="722313" y="3305176"/><a:ext cx="7772400" cy="1021556"/>',
                '<a:off x="722313" y="2500000"/><a:ext cx="5600000" cy="1500000"/>')
    text = once(text, '<a:defRPr sz="3000" b="1" cap="all"/>',
                '<a:defRPr sz="4000" b="1"><a:solidFill><a:schemeClr val="bg1"/></a:solidFill></a:defRPr>')
    text = once(text, '<a:off x="722313" y="2180035"/><a:ext cx="7772400" cy="1125140"/>',
                '<a:off x="722313" y="1400000"/><a:ext cx="5600000" cy="1000000"/>')
    return text.replace('<a:schemeClr val="tx1"><a:tint val="75000"/></a:schemeClr>', '<a:schemeClr val="bg1"/>')


def build(source, spec):
    changes = {"ppt/theme/theme1.xml": theme, "ppt/slideMasters/slideMaster1.xml": master,
               "ppt/slideLayouts/slideLayout1.xml": title_layout,
               "ppt/slideLayouts/slideLayout3.xml": section_layout}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as out:
        for info in source.infolist():
            content = source.read(info.filename)
            if info.filename in changes:
                content = changes[info.filename](content.decode("utf8"), spec).encode("utf8")
            fixed = zipfile.ZipInfo(info.filename, date_time=(2026, 1, 1, 0, 0, 0))
            fixed.compress_type = zipfile.ZIP_DEFLATED
            fixed.external_attr = info.external_attr
            out.writestr(fixed, content)
    return buffer.getvalue()


def main():
    data = subprocess.run(["pandoc", "--print-default-data-file", "reference.pptx"], capture_output=True, check=True).stdout
    source = zipfile.ZipFile(io.BytesIO(data))
    os.makedirs(os.path.join(ASSETS, "slide-themes"), exist_ok=True)
    for name, spec in THEMES.items():
        built = build(source, spec)
        targets = [os.path.join(ASSETS, "slide-themes", name + ".pptx")]
        if name == "blue":
            targets.append(os.path.join(ASSETS, "reference.pptx"))
        for target in targets:
            with open(target, "wb") as handle:
                handle.write(built)
            print(f"✓ {os.path.realpath(target)}")


main()
