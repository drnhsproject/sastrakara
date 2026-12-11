#!/usr/bin/env python3
"""pptx-icons.py: give a deck line-art icons that fit its topic.

Usage: pptx-icons.py <deck.pptx> <motif>

Motifs: document (default look), data, team, process, secure. The art on the title slide, the
content slides and the section slides is replaced, in the colours the template already uses.
A template with no art (the blue theme) is left as it is. The deck is rewritten in place.

Exit 0 done or nothing to do, 2 usage error or unknown motif. Standard library only.
"""
import importlib.util
import os
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.realpath(__file__))
spec = importlib.util.spec_from_file_location("slide_art", os.path.join(HERE, "slide_art.py"))
art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)


def main():
    if len(sys.argv) != 3:
        print("✗ Usage: pptx-icons.py <deck.pptx> <motif>", file=sys.stderr)
        sys.exit(2)
    path, motif = sys.argv[1:]
    if motif not in art.MOTIFS:
        print(f"✗ Unknown icon motif '{motif}'. Choose one of: {', '.join(art.MOTIFS)}", file=sys.stderr)
        sys.exit(2)
    try:
        source = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as error:
        print(f"✗ {error}", file=sys.stderr)
        sys.exit(2)
    handle, temp = tempfile.mkstemp(suffix=".pptx", dir=os.path.dirname(os.path.abspath(path)))
    os.close(handle)
    changed = 0
    try:
        with source, zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as out:
            for info in source.infolist():
                data = source.read(info.filename)
                place = art.PARTS.get(info.filename)
                if place:
                    before = data.decode("utf8")
                    after = art.swap(before, place, motif)
                    changed += after != before
                    data = after.encode("utf8")
                out.writestr(info, data)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.remove(temp)
    print(f"✓ icons: {motif}" if changed else "  icons: this template has none; left as it is")


main()
