#!/usr/bin/env python3
"""check-images.py: refuse a document whose images could pull in files they should not.

Usage: pandoc -t json <file.md> | check-images.py <document-folder>

Reads pandoc's own parse of the document, so every image syntax is covered
(inline, reference-style, implicit references, images inside links or metadata)
instead of only the forms a text pattern would recognise.

Every image target must be a relative png/jpg/jpeg path to a regular file inside
the document's folder: no URL, no absolute path, no "..", no symlink anywhere on
the way, also after percent-decoding.

Exit codes: 0 all images safe, 3 an unsafe or missing image. Standard library only.
"""
import json
import os
import struct
import sys
import zlib
from urllib.parse import unquote


def image_targets(node):
    """Yield the target of every Image element anywhere in the pandoc JSON tree."""
    if isinstance(node, dict):
        if node.get("t") == "Image":
            yield node["c"][2][0]
        for value in node.values():
            yield from image_targets(value)
    elif isinstance(node, list):
        for value in node:
            yield from image_targets(value)


def parse_image_dimensions(data, expected_ext=""):
    """Validate PNG or JPEG bytes and return (width, height), raising ValueError on corruption."""
    if not data:
        raise ValueError("image file is empty")
    ext = expected_ext.lower()
    if ext == ".png" or (not ext and data.startswith(b"\x89PNG\r\n\x1a\n")):
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("corrupted or unreadable PNG header")
        pos = 8
        width = height = 0
        saw_ihdr = saw_idat = saw_iend = False
        while pos + 12 <= len(data):
            length = struct.unpack(">I", data[pos:pos + 4])[0]
            ctype = data[pos + 4:pos + 8]
            end = pos + 8 + length
            if end + 4 > len(data):
                raise ValueError("truncated PNG chunk")
            payload = data[pos + 8:end]
            crc = struct.unpack(">I", data[end:end + 4])[0]
            if (zlib.crc32(payload, zlib.crc32(ctype)) & 0xFFFFFFFF) != crc:
                raise ValueError("corrupted PNG chunk checksum")
            if not saw_ihdr:
                if ctype != b"IHDR" or length != 13:
                    raise ValueError("missing PNG IHDR chunk")
                width, height = struct.unpack(">II", payload[:8])
                saw_ihdr = True
            elif ctype == b"IDAT":
                saw_idat = True
            elif ctype == b"IEND":
                if length != 0:
                    raise ValueError("invalid PNG IEND chunk")
                saw_iend = True
                break
            pos = end + 4
        if not (saw_ihdr and saw_idat and saw_iend and width > 0 and height > 0):
            raise ValueError("incomplete or invalid PNG image")
        return width, height

    if ext in (".jpg", ".jpeg") or (not ext and data.startswith(b"\xff\xd8")):
        if not data.startswith(b"\xff\xd8"):
            raise ValueError("corrupted or unreadable JPEG header")
        pos = 2
        width = height = 0
        saw_eoi = False
        sof_markers = {
            0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
            0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
        }
        while pos < len(data):
            if data[pos] != 0xFF:
                raise ValueError("corrupted JPEG marker")
            while pos < len(data) and data[pos] == 0xFF:
                pos += 1
            if pos >= len(data):
                break
            marker = data[pos]
            pos += 1
            if marker in (0x00, 0x01, 0xD8) or 0xD0 <= marker <= 0xD7:
                continue
            if marker == 0xD9:
                saw_eoi = True
                break
            if pos + 2 > len(data):
                raise ValueError("truncated JPEG segment")
            seg_len = struct.unpack(">H", data[pos:pos + 2])[0]
            if seg_len < 2 or pos + seg_len > len(data):
                raise ValueError("invalid JPEG segment length")
            if marker in sof_markers:
                if seg_len < 7:
                    raise ValueError("invalid JPEG SOF segment")
                height, width = struct.unpack(">HH", data[pos + 3:pos + 7])
            if marker == 0xDA:
                saw_eoi = b"\xff\xd9" in data[pos + seg_len:]
                break
            pos += seg_len
        if not (width > 0 and height > 0 and saw_eoi):
            raise ValueError("incomplete or corrupted JPEG image")
        return width, height

    raise ValueError("unsupported image format")


def problem(target, folder):
    """Return why the target is refused, or None if it is safe."""
    for form in {target, unquote(target)}:
        if not form or form.startswith(("/", "\\", "~")) or ":" in form:
            return "unsafe image path"
        if ".." in form:
            return "unsafe image path"
    path = unquote(target)
    _, ext = os.path.splitext(path.lower())
    if ext not in (".png", ".jpg", ".jpeg"):
        return "image must be png/jpg"
    folder = os.path.realpath(folder)
    candidate = os.path.join(folder, path)
    walked = folder
    for part in os.path.normpath(path).split(os.sep):
        walked = os.path.join(walked, part)
        if os.path.islink(walked):
            return "image path goes through a symlink"
    if not os.path.isfile(candidate):
        return "image missing"
    if os.path.commonpath([folder, os.path.realpath(candidate)]) != folder:
        return "image outside the document folder"
    try:
        with open(candidate, "rb") as handle:
            parse_image_dimensions(handle.read(), expected_ext=ext)
    except (OSError, ValueError) as exc:
        return str(exc)
    return None


def main():
    if len(sys.argv) != 2:
        sys.exit("✗ Usage: pandoc -t json <file.md> | check-images.py <document-folder>")
    document = json.load(sys.stdin)
    for target in image_targets(document):
        reason = problem(target, sys.argv[1])
        if reason:
            print(f"✗ {reason[0].upper()}{reason[1:]}: {target}", file=sys.stderr)
            sys.exit(3)


if __name__ == "__main__":
    main()
