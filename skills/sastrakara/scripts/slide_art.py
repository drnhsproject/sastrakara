"""slide_art.py: line-art decoration for the slide templates, in five topic motifs.

Loaded by build-pptx-template.py and pptx-icons.py by file path (they run with python -I).
Every shape made here is named "Art ...", so a deck's art can be found and swapped.

Motifs: document, data, team, process, secure. Three places: cover (the title slide's
colour block), corner (a small icon top right of content slides), section (the right side
of a section-divider slide). Each place stays inside its own area, clear of the text.
"""
import re

MOTIFS = ("document", "data", "team", "process", "secure")
WEIGHT = 28575  # 2.25 pt

# Areas the art may use (EMU), and the text boxes that must stay clear of them.
AREAS = {
    "cover": (5450000, 750000, 8500000, 4450000),
    "corner": (7480000, 200000, 8700000, 950000),
    "section": (6500000, 500000, 8800000, 3700000),
}


def line_art(shape_id, name, kind, x, y, w, h, colour, weight=WEIGHT, flip=False, arrow=False, adj=None, rot=0, fill=None):
    flip_attr = ' flipV="1"' if flip else ""
    rot_attr = f' rot="{rot}"' if rot else ""
    guides = "".join(f'<a:gd name="{n}" fmla="val {v}"/>' for n, v in (adj or {}).items())
    ends = '<a:tailEnd type="triangle" w="med" len="med"/>' if arrow else ""
    paint = f'<a:solidFill><a:schemeClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="Art {name}"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>'
            f'<p:spPr><a:xfrm{rot_attr}{flip_attr}><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            f'<a:prstGeom prst="{kind}"><a:avLst>{guides}</a:avLst></a:prstGeom>{paint}'
            f'<a:ln w="{weight}" cap="rnd"><a:solidFill><a:schemeClr val="{colour}"/></a:solidFill><a:round/>{ends}</a:ln></p:spPr>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody></p:sp>')


class Pen:
    """Draws shapes in one colour with running shape ids."""

    def __init__(self, colour, first_id):
        self.colour, self.next_id, self.out = colour, first_id, []

    def add(self, name, kind, x, y, w, h, **options):
        self.out.append(line_art(self.next_id, name, kind, int(x), int(y), int(w), int(h), self.colour, **options))
        self.next_id += 1

    def line(self, name, x1, y1, x2, y2, arrow=False):
        left, top = min(x1, x2), min(y1, y2)
        rising = (x2 - x1) * (y2 - y1) < 0
        self.add(name, "line", left, top, abs(x2 - x1), abs(y2 - y1), flip=rising, arrow=arrow)

    def polyline(self, name, x, y, w, h, points, arrow_end=False):
        pairs = list(zip(points, points[1:]))
        for n, ((a, b), (c, d)) in enumerate(pairs):
            self.line(f"{name} {n + 1}", x + w * a // 100, y + h * b // 100, x + w * c // 100, y + h * d // 100,
                      arrow=arrow_end and n == len(pairs) - 1)

    # --- icons -----------------------------------------------------------------
    def sparkle(self, x, y, size):
        self.add("sparkle", "star4", x, y, size, size, weight=WEIGHT * 2 // 3)

    def document(self, x, y, w, h):
        self.add("document", "roundRect", x, y, w, h)
        for n in range(4):
            width = w * 3 // 5 if n < 3 else w * 2 // 5
            yy = y + h * (3 + 2 * n) // 10
            self.line(f"document line {n + 1}", x + w // 5, yy, x + w // 5 + width, yy)

    def magnifier(self, x, y, size):
        lens = size * 7 // 10
        self.add("magnifier lens", "ellipse", x, y, lens, lens)
        start = lens * 85 // 100
        self.line("magnifier handle", x + start, y + start, x + size, y + size)

    def check(self, x, y, size):
        self.add("check ring", "ellipse", x, y, size, size)
        self.polyline("check mark", x + size // 4, y + size // 4, size // 2, size // 2, [(0, 55), (38, 90), (100, 10)])

    def bars(self, x, y, w, h):
        bar = w // 5
        for n, height in enumerate((40, 65, 90)):
            self.add(f"bar {n + 1}", "roundRect", x + n * (bar + bar // 2), y + h * (100 - height) // 100, bar, h * height // 100)
        self.line("bar baseline", x - bar // 3, y + h, x + w, y + h)

    def trend(self, x, y, w, h):
        self.polyline("trend", x, y, w, h, [(0, 100), (35, 55), (58, 78), (100, 8)], arrow_end=True)

    def pie(self, x, y, size):
        self.add("pie", "ellipse", x, y, size, size)
        self.line("pie slice 1", x + size // 2, y, x + size // 2, y + size // 2)
        self.line("pie slice 2", x + size // 2, y + size // 2, x + size, y + size // 2)

    def person(self, x, y, size):
        self.add("person head", "ellipse", x + size * 3 // 10, y, size * 4 // 10, size * 4 // 10)
        self.add("person body", "roundRect", x + size // 10, y + size * 5 // 10, size * 8 // 10, size * 5 // 10, adj={"adj": 50000})

    def bubble(self, x, y, w, h):
        self.add("speech bubble", "wedgeRoundRectCallout", x, y, w, h, adj={"adj1": -20000, "adj2": 70000, "adj3": 16667})
        for n in range(2):
            yy = y + h * (4 + 2 * n) // 10
            self.line(f"speech line {n + 1}", x + w // 6, yy, x + w * 5 // 6 - n * w // 4, yy)

    def step(self, x, y, w, h, number):
        self.add(f"step {number}", "roundRect", x, y, w, h)

    def chevron(self, x, y, w, h):
        self.add("chevron", "chevron", x, y, w, h)

    def shield(self, x, y, w, h):
        self.polyline("shield", x, y, w, h, [(0, 0), (100, 0), (100, 50), (50, 100), (0, 50), (0, 0)])
        self.check(x + w // 4, y + h // 5, w // 2)

    def lock(self, x, y, w, h):
        left, right, top = x + w * 2 // 10, x + w * 8 // 10, y - h * 5 // 10
        self.line("lock shackle left", left, top, left, y)
        self.line("lock shackle right", right, top, right, y)
        self.line("lock shackle top", left, top, right, top)
        self.add("lock body", "roundRect", x, y, w, h)
        self.add("lock keyhole", "ellipse", x + w * 4 // 10, y + h * 3 // 10, w // 5, w // 5)


def draw(motif, place, pen):
    if motif not in MOTIFS:
        raise ValueError(f"unknown motif {motif!r}")
    PLACES[motif][place](pen)


def _cover_document(p):
    p.document(5750000, 800000, 1500000, 1900000)
    p.check(7350000, 2600000, 950000)
    p.magnifier(5450000, 2950000, 1250000)
    p.sparkle(7850000, 800000, 380000)
    p.sparkle(5450000, 950000, 240000)
    p.sparkle(6350000, 4150000, 200000)


def _cover_data(p):
    p.trend(5600000, 900000, 2200000, 900000)
    p.bars(5750000, 2150000, 1700000, 1500000)
    p.pie(7300000, 2800000, 950000)
    p.sparkle(7950000, 1000000, 340000)
    p.sparkle(5500000, 4000000, 220000)


def _cover_team(p):
    p.bubble(6200000, 800000, 1700000, 800000)
    p.person(5450000, 2100000, 850000)
    p.person(6400000, 1800000, 1150000)
    p.person(7600000, 2100000, 850000)
    p.sparkle(8000000, 900000, 300000)
    p.sparkle(5600000, 3900000, 240000)
    p.sparkle(7300000, 4000000, 200000)


def _cover_process(p):
    for n, x in enumerate((5450000, 6550000, 7650000)):
        p.step(x, 2000000, 700000, 900000, n + 1)
        if n < 2:
            p.line(f"flow arrow {n + 1}", x + 740000, 2450000, x + 1060000, 2450000, arrow=True)
    for n in range(3):
        p.chevron(5750000 + n * 800000, 900000, 650000, 700000)
    p.check(6600000, 3350000, 900000)
    p.sparkle(8000000, 3500000, 300000)
    p.sparkle(5500000, 3700000, 220000)


def _cover_secure(p):
    p.shield(6150000, 800000, 1600000, 2000000)
    p.lock(5550000, 3350000, 800000, 650000)
    p.sparkle(7900000, 3350000, 360000)
    p.sparkle(8000000, 900000, 260000)
    p.sparkle(6900000, 3950000, 200000)


def _corner_document(p):
    p.document(8200000, 250000, 360000, 480000)
    p.sparkle(7550000, 260000, 280000)
    p.sparkle(7900000, 620000, 160000)


def _corner_data(p):
    p.bars(8080000, 330000, 420000, 380000)
    p.sparkle(7480000, 260000, 300000)
    p.sparkle(7820000, 700000, 160000)


def _corner_team(p):
    p.person(8000000, 260000, 330000)
    p.person(8350000, 260000, 330000)
    p.sparkle(7550000, 260000, 280000)


def _corner_process(p):
    p.chevron(7900000, 330000, 260000, 340000)
    p.chevron(8200000, 330000, 260000, 340000)
    p.chevron(8500000, 330000, 160000, 340000)
    p.sparkle(7520000, 280000, 280000)


def _corner_secure(p):
    p.shield(8200000, 220000, 400000, 520000)
    p.sparkle(7550000, 260000, 280000)
    p.sparkle(7900000, 600000, 160000)


def _section_document(p):
    p.document(7050000, 800000, 1300000, 1700000)
    p.check(7800000, 2400000, 800000)
    p.sparkle(6600000, 3000000, 240000)
    p.sparkle(8300000, 800000, 340000)


def _section_data(p):
    p.trend(6800000, 700000, 1500000, 600000)
    p.bars(6900000, 1500000, 1300000, 1100000)
    p.sparkle(8300000, 2900000, 380000)
    p.sparkle(6600000, 3300000, 220000)


def _section_team(p):
    p.bubble(7150000, 600000, 1400000, 700000)
    p.person(6600000, 1800000, 800000)
    p.person(7500000, 1600000, 1000000)
    p.sparkle(8400000, 2900000, 300000)
    p.sparkle(6700000, 3200000, 200000)


def _section_process(p):
    for n in range(3):
        p.chevron(6650000 + n * 750000, 1400000, 600000, 700000)
    p.check(7200000, 2500000, 800000)
    p.sparkle(8400000, 800000, 320000)
    p.sparkle(6700000, 3200000, 200000)


def _section_secure(p):
    p.shield(7100000, 700000, 1300000, 1650000)
    p.sparkle(8400000, 2700000, 320000)
    p.sparkle(6700000, 2900000, 220000)


PLACES = {
    "document": {"cover": _cover_document, "corner": _corner_document, "section": _section_document},
    "data": {"cover": _cover_data, "corner": _corner_data, "section": _section_data},
    "team": {"cover": _cover_team, "corner": _corner_team, "section": _section_team},
    "process": {"cover": _cover_process, "corner": _corner_process, "section": _section_process},
    "secure": {"cover": _cover_secure, "corner": _corner_secure, "section": _section_secure},
}


def shapes(motif, place, colour, first_id):
    pen = Pen(colour, first_id)
    draw(motif, place, pen)
    return "".join(pen.out)


ART = re.compile(r'<p:sp><p:nvSpPr><p:cNvPr id="\d+" name="Art [^"]*"/>.*?</p:sp>', re.S)
COLOUR = re.compile(r'<a:ln w="\d+" cap="rnd"><a:solidFill><a:schemeClr val="(\w+)"/>')
PARTS = {"ppt/slideMasters/slideMaster1.xml": "corner", "ppt/slideLayouts/slideLayout1.xml": "cover",
         "ppt/slideLayouts/slideLayout3.xml": "section"}


def swap(text, place, motif):
    """Replace the art of one part with `motif`'s art, in the colour the old art used. No art: unchanged."""
    found = list(ART.finditer(text))
    if not found:
        return text
    colour = COLOUR.search(found[0].group(0)).group(1)
    first = found[0].start()
    stripped = ART.sub("", text)
    return stripped[:first] + shapes(motif, place, colour, 200) + stripped[first:]
