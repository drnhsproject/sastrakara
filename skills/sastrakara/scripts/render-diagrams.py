#!/usr/bin/env python3
"""render-diagrams.py: render Mermaid and Graphviz blocks to PNGs for DOCX conversion.

Usage: render-diagrams.py <source.md> <work_dir> <output.md>

Reads <source.md> without modifying it, renders `mermaid` (via `mmdc`) and
`dot`/`graphviz` (via `dot`) fenced blocks into PNG images inside <work_dir>
using modern styling, left-to-right landscape orientation, and orthogonal
connector defaults (unless overridden by the diagram source), and writes the
updated Markdown to <output.md>.

If `mmdc` or `dot` is not installed, emits a warning to stderr and keeps the
original fenced block so Pandoc and finish-docx.py render it inside a styled
monospace box. If an installed renderer fails on invalid syntax, exits 5.
Standard library only.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys


def _load_image_helpers():
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "check-images.py")
    spec = importlib.util.spec_from_file_location("check_images", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.parse_image_dimensions, module.problem


parse_image_dimensions, check_image_problem = _load_image_helpers()

MERMAID_CONFIG = {
    "theme": "base",
    "themeVariables": {
        "primaryColor": "#EFF6FF",
        "primaryTextColor": "#0F172A",
        "primaryBorderColor": "#3B82F6",
        "lineColor": "#475569",
        "secondaryColor": "#F8FAFC",
        "tertiaryColor": "#F1F5F9",
        "fontFamily": "Helvetica, Arial, sans-serif",
    },
    "flowchart": {
        "curve": "stepAfter",
        "htmlLabels": True,
    },
}

DOT_PALETTE = (
    'graph [bgcolor="white", fontname="Helvetica", pad="0.3", nodesep="0.45", ranksep="0.65"]; '
    'node [shape=box, style="rounded,filled", fillcolor="#EFF6FF", color="#3B82F6", '
    'fontcolor="#0F172A", fontname="Helvetica", fontsize="11"]; '
    'edge [color="#475569", fontname="Helvetica", fontsize="10"];'
)


def parse_fence_tag(info):
    """Extract lowercase fence language tag from an opening backtick fence."""
    info = info.strip()
    if not info:
        return ""
    attr = re.match(r"^\{\s*\.([A-Za-z0-9_-]+)", info)
    if attr:
        return attr.group(1).lower()
    return info.split()[0].lower()


def prepare_mermaid(source):
    """Default bare `flowchart` / `graph` headers to LR orientation unless overridden."""
    lines = source.splitlines()
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if not stripped or stripped.startswith("%%"):
            index += 1
            continue
        if stripped == "---":
            end = index + 1
            while end < len(lines) and lines[end].strip() != "---":
                end += 1
            index = end + 1
            continue
        if re.match(r"^(flowchart|graph)\s*$", stripped, re.I):
            lines[index] = re.sub(r"^(flowchart|graph)\s*$", r"\1 LR", stripped, flags=re.I)
        break
    return "\n".join(lines) + ("\n" if source.endswith("\n") else "")


def prepare_dot(source):
    """Inject LR, ortho splines, and modern palette defaults unless overridden."""
    defaults = []
    if not re.search(r"\brankdir\s*=", source):
        defaults.append("rankdir=LR;")
    if not re.search(r"\bsplines\s*=", source):
        defaults.append("splines=ortho;")
    defaults.append(DOT_PALETTE)
    injected = "\n  " + " ".join(defaults) + "\n"
    leading = r"(?:\s|//[^\n]*|#[^\n]*|/\*.*?\*/)*"
    return re.sub(
        rf"^({leading}(?:strict\s+)?(?:di)?graph\b[^{{]*\{{)",
        r"\1" + injected,
        source,
        count=1,
        flags=re.I | re.S,
    )


def validate_dot_images(source, source_dir):
    """Reject DOT image/shapefile/<IMG SRC> attributes outside source_dir or any imagepath."""
    if re.search(r"\bimagepath\s*=", source, re.I):
        print("✗ Unsafe DOT attribute: imagepath is not allowed", file=sys.stderr)
        sys.exit(3)
    patterns = (
        r"""\b(?:image|shapefile)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s,;\]\}]+))""",
        r"""<img\b[^>]*\bsrc\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+?)(?=/?>|\s))""",
    )
    for pattern in patterns:
        for match in re.finditer(pattern, source, re.I):
            target = next(group for group in match.groups() if group is not None)
            reason = check_image_problem(target, source_dir)
            if reason:
                print(f"✗ Unsafe or invalid DOT image ({reason}): {target}", file=sys.stderr)
                sys.exit(3)


def _run_renderer(cmd, out_png, label, cwd=None):
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if result.returncode != 0 or not os.path.isfile(out_png):
        detail = (result.stderr or result.stdout or "unknown error").strip()
        print(f"✗ {label} rendering failed:\n{detail}", file=sys.stderr)
        sys.exit(5)
    try:
        with open(out_png, "rb") as handle:
            parse_image_dimensions(handle.read(), expected_ext=".png")
    except (OSError, ValueError) as exc:
        print(f"✗ {label} produced an invalid PNG ({exc})", file=sys.stderr)
        sys.exit(5)


def render_mermaid(source, out_png, work_dir, index, warned):
    mmdc = shutil.which("mmdc")
    if not mmdc:
        if "mermaid" not in warned:
            print(
                "⚠ Mermaid renderer (mmdc) not found; rendering mermaid block as styled monospace text.",
                file=sys.stderr,
            )
            warned.add("mermaid")
        return False
    in_file = os.path.join(work_dir, f"__sastrakara_diagram_{index}.mmd")
    cfg_file = os.path.join(work_dir, "__sastrakara_mermaid.json")
    with open(in_file, "w", encoding="utf8") as handle:
        handle.write(prepare_mermaid(source))
    if not os.path.exists(cfg_file):
        with open(cfg_file, "w", encoding="utf8") as handle:
            json.dump(MERMAID_CONFIG, handle)
    _run_renderer(
        [mmdc, "-i", in_file, "-o", out_png, "-c", cfg_file, "-b", "white", "-s", "2"],
        out_png,
        "Mermaid",
    )
    return True


def render_dot(source, out_png, work_dir, source_dir, index, warned):
    validate_dot_images(source, source_dir)
    dot_bin = shutil.which("dot")
    if not dot_bin:
        if "dot" not in warned:
            print(
                "⚠ Graphviz renderer (dot) not found; rendering dot block as styled monospace text.",
                file=sys.stderr,
            )
            warned.add("dot")
        return False
    in_file = os.path.join(work_dir, f"__sastrakara_diagram_{index}.dot")
    with open(in_file, "w", encoding="utf8") as handle:
        handle.write(prepare_dot(source))
    _run_renderer(
        [dot_bin, "-Tpng", "-Gdpi=150", f"-o{out_png}", in_file],
        out_png,
        "Graphviz",
        cwd=source_dir,
    )
    return True


def main():
    if len(sys.argv) != 4:
        sys.exit("Usage: render-diagrams.py <source.md> <work_dir> <output.md>")
    source_path, work_dir, output_path = sys.argv[1:4]
    work_dir = os.path.realpath(work_dir)
    source_dir = os.path.dirname(os.path.realpath(source_path))
    with open(source_path, encoding="utf8") as handle:
        raw = handle.read().replace("\r\n", "\n")
    lines = raw.split("\n")

    out_lines = []
    index = 0
    if lines and lines[0] == "---":
        out_lines.append(lines[0])
        index = 1
        while index < len(lines):
            out_lines.append(lines[index])
            if lines[index] == "---":
                index += 1
                break
            index += 1

    warned = set()
    diagram_count = 0
    while index < len(lines):
        line = lines[index]
        fence_match = re.match(r"^([ \t]*)(`{3,})(.*)$", line)
        if not fence_match:
            out_lines.append(line)
            index += 1
            continue
        indent = fence_match.group(1)
        fence_ticks = len(fence_match.group(2))
        tag = parse_fence_tag(fence_match.group(3))
        block_lines = [line]
        body_lines = []
        index += 1
        closed = False
        while index < len(lines):
            cur = lines[index]
            block_lines.append(cur)
            close_match = re.match(r"^\s*(`{3,})\s*$", cur)
            index += 1
            if close_match and len(close_match.group(1)) >= fence_ticks:
                closed = True
                break
            body_lines.append(cur)
        if not closed or tag not in ("mermaid", "dot", "graphviz"):
            out_lines.extend(block_lines)
            continue

        diagram_count += 1
        png_name = f"__sastrakara_diagram_{diagram_count}.png"
        png_path = os.path.join(work_dir, png_name)
        diagram_source = "\n".join(body_lines) + "\n"
        rendered = (
            render_mermaid(diagram_source, png_path, work_dir, diagram_count, warned)
            if tag == "mermaid"
            else render_dot(diagram_source, png_path, work_dir, source_dir, diagram_count, warned)
        )
        if rendered:
            out_lines.append(f"{indent}![Diagram {diagram_count}]({png_name})")
        else:
            out_lines.extend(block_lines)

    with open(output_path, "w", encoding="utf8") as handle:
        handle.write("\n".join(out_lines))


if __name__ == "__main__":
    main()
