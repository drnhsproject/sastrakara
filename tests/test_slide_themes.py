import os
import re
import subprocess
import importlib.util
import unittest
import zipfile

from tests.helpers import ASSETS, SCRIPTS, TempProject, python

_spec = importlib.util.spec_from_file_location("slide_art", os.path.join(SCRIPTS, "slide_art.py"))
art = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(art)

THEMES = os.path.join(ASSETS, "slide-themes")
ACCENT = {"blue": "1D4E89", "sage": "7DBE8E", "teal": "0E7490", "coral": "E8573A"}
DECK = "---\ntitle: Deck\n---\n\n## One\n\n- a\n- b\n\n## Two\n\nText.\n"


def part(path, name):
    with zipfile.ZipFile(path) as archive:
        return archive.read(name).decode("utf8")


class SlideThemes(TempProject):
    def test_every_theme_exists_with_its_own_palette(self):
        for name, accent in ACCENT.items():
            path = os.path.join(THEMES, name + ".pptx")
            self.assertTrue(os.path.isfile(path), path)
            self.assertIn(f'<a:accent1><a:srgbClr val="{accent}"/>', part(path, "ppt/theme/theme1.xml"))

    def test_default_template_is_the_blue_theme(self):
        with open(os.path.join(ASSETS, "reference.pptx"), "rb") as default, \
                open(os.path.join(THEMES, "blue.pptx"), "rb") as blue:
            self.assertEqual(default.read(), blue.read())

    def test_card_themes_use_line_art_cards_and_a_colour_section_page(self):
        for name in ("sage", "teal", "coral"):
            path = os.path.join(THEMES, name + ".pptx")
            master = part(path, "ppt/slideMasters/slideMaster1.xml")
            cover = part(path, "ppt/slideLayouts/slideLayout1.xml")
            section = part(path, "ppt/slideLayouts/slideLayout3.xml")
            self.assertIn('prst="roundRect"', master, name)
            self.assertIn("<a:noFill/><a:ln w=", master, name)  # outline-only icons
            self.assertIn('name="Art magnifier lens"', cover, name)
            self.assertIn('name="Art check mark 1"', cover, name)
            self.assertIn("<p:bg><p:bgPr>", section, name)
            self.assertNotIn('name="Cover circle"', cover, name)

    def test_pandoc_builds_a_deck_with_every_theme(self):
        source = self.write("d.md", DECK)
        for name in ACCENT:
            out = os.path.join(self.project, name + ".pptx")
            subprocess.run(["pandoc", source, "--slide-level=2", "--reference-doc",
                            os.path.join(THEMES, name + ".pptx"), "-o", out], check=True)
            with zipfile.ZipFile(out) as archive:
                slides = [n for n in archive.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)]
            self.assertEqual(len(slides), 3, name)


def boxes(xml):
    """(name, placeholder type or None, x0, y0, x1, y1) of every shape with an explicit position."""
    found = []
    for block in re.findall(r"<p:sp>.*?</p:sp>", xml, re.S):
        name = re.search(r'<p:cNvPr id="\d+" name="([^"]*)"', block).group(1)
        kind = re.search(r'<p:ph(?: type="(\w+)")?', block)
        pos = re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>', block)
        if pos:
            x, y, w, h = map(int, pos.groups())
            found.append((name, kind.group(1) or "body" if kind else None, x, y, x + w, y + h))
    return found


class IconsFitTheirPlace(TempProject):
    def check(self, xml, place, label):
        shapes = boxes(xml)
        text_boxes = [b for b in shapes if b[1] in ("title", "ctrTitle", "body", "subTitle")]
        left, top, right, bottom = art.AREAS[place]
        for name, _, x0, y0, x1, y1 in shapes:
            if not name.startswith("Art "):
                continue
            self.assertTrue(left <= x0 and top <= y0 and x1 <= right and y1 <= bottom, f"{label}: {name} leaves its area")
            for t_name, _, tx0, ty0, tx1, ty1 in text_boxes:
                clear = x1 <= tx0 or x0 >= tx1 or y1 <= ty0 or y0 >= ty1
                self.assertTrue(clear, f"{label}: {name} overlaps the text box {t_name}")

    def test_no_icon_touches_a_text_box_in_any_theme_or_motif(self):
        parts = {"corner": "ppt/slideMasters/slideMaster1.xml", "cover": "ppt/slideLayouts/slideLayout1.xml",
                 "section": "ppt/slideLayouts/slideLayout3.xml"}
        for theme in ("sage", "teal", "coral"):
            path = os.path.join(THEMES, theme + ".pptx")
            for motif in art.MOTIFS:
                for place, member in parts.items():
                    xml = art.swap(part(path, member), place, motif)
                    self.assertIn('name="Art ', xml, f"{theme}/{motif}/{place}")
                    self.check(xml, place, f"{theme}/{motif}/{place}")

    def test_pptx_icons_swaps_the_art_and_leaves_blue_alone(self):
        deck = os.path.join(self.project, "d.pptx")
        with open(os.path.join(THEMES, "sage.pptx"), "rb") as source, open(deck, "wb") as target:
            target.write(source.read())
        result = python("pptx-icons.py", deck, "secure")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('name="Art shield 1"', part(deck, "ppt/slideLayouts/slideLayout1.xml"))
        self.assertNotIn('name="Art magnifier lens"', part(deck, "ppt/slideLayouts/slideLayout1.xml"))
        blue = os.path.join(self.project, "b.pptx")
        with open(os.path.join(THEMES, "blue.pptx"), "rb") as source, open(blue, "wb") as target:
            target.write(source.read())
        before = part(blue, "ppt/slideLayouts/slideLayout1.xml")
        self.assertEqual(python("pptx-icons.py", blue, "data").returncode, 0)
        self.assertEqual(part(blue, "ppt/slideLayouts/slideLayout1.xml"), before)

    def test_unknown_motif_exits_2(self):
        deck = os.path.join(self.project, "d.pptx")
        with open(os.path.join(THEMES, "sage.pptx"), "rb") as source, open(deck, "wb") as target:
            target.write(source.read())
        self.assertEqual(python("pptx-icons.py", deck, "rocket").returncode, 2)


if __name__ == "__main__":
    unittest.main()
