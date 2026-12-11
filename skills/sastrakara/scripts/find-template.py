#!/usr/bin/env python3
"""find-template.py: print the style template to use for a document.

Usage: find-template.py <document> <template-filename>

First match wins: _template/<template-filename> in the document's folder or any
folder above it, up to the project root (the folder that holds .git); outside a
git project, only the document's folder and its parent. Otherwise the standard
file shipped in this skill's assets folder.

Exit 0: path printed. Exit 1: no such template anywhere. Exit 2: usage error.
Standard library only.
"""
import os
import sys

ASSETS = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "assets")


def find(document, name):
    folder = os.path.realpath(os.path.dirname(os.path.abspath(document)))
    probe, in_git = folder, False
    while True:
        if os.path.exists(os.path.join(probe, ".git")):
            in_git = True
            break
        parent = os.path.dirname(probe)
        if parent == probe:
            break
        probe = parent
    levels = 64 if in_git else 2
    while levels > 0:
        candidate = os.path.join(folder, "_template", name)
        if os.path.isfile(candidate):
            return candidate
        if os.path.exists(os.path.join(folder, ".git")) or folder == os.path.dirname(folder):
            break
        folder = os.path.dirname(folder)
        levels -= 1
    bundled = os.path.realpath(os.path.join(ASSETS, name))
    return bundled if os.path.isfile(bundled) else None


def main():
    if len(sys.argv) != 3 or "/" in sys.argv[2] or sys.argv[2].startswith("."):
        sys.exit("✗ Usage: find-template.py <document> <template-filename>")
    found = find(sys.argv[1], sys.argv[2])
    if not found:
        print(f"✗ no template named {sys.argv[2]}", file=sys.stderr)
        sys.exit(1)
    print(found)


main()
