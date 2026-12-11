#!/usr/bin/env python3
"""init-template.py: copy the default template folder into a project, once.

Usage: init-template.py <docs-folder> [--lang id|en]

Creates <docs-folder>/_template with the default content skeleton, the default
style templates and a short readme. If <docs-folder>/_template already exists,
nothing is copied or overwritten. Standard library only.
"""
import os
import shutil
import sys
import tempfile

SKILL = os.path.realpath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(SKILL, "assets")


def main():
    args = sys.argv[1:]
    lang = "en"
    docs = ""
    while args:
        item = args.pop(0)
        if item == "--lang" and args:
            lang = args.pop(0)[:2].lower()
        elif not docs and not item.startswith("--"):
            docs = item
        else:
            sys.exit("✗ Usage: init-template.py <docs-folder> [--lang id|en]")
    if not docs:
        sys.exit("✗ Usage: init-template.py <docs-folder> [--lang id|en]")
    code = lang if lang in ("id", "en") else "en"

    target = os.path.join(docs, "_template")
    if os.path.lexists(target):
        print(f"kept: {target} already exists, nothing copied")
        return
    os.makedirs(docs, exist_ok=True)
    staging = tempfile.mkdtemp(prefix=".template-", dir=docs)
    pairs = [
        (f"document-skeleton.{code}.md", "document-skeleton.md"),
        ("reference.docx", "reference.docx"),
        ("reference.pptx", "reference.pptx"),
        (f"template-readme.{code}.md", "README.md"),
    ]
    try:
        for source, name in pairs:
            shutil.copyfile(os.path.join(ASSETS, source), os.path.join(staging, name))
        os.rename(staging, target)
    except OSError as error:
        shutil.rmtree(staging, ignore_errors=True)
        sys.exit(f"✗ Could not create {target}: {error}")
    for _, name in pairs:
        print(f"copied: {os.path.join(target, name)}")

main()
