#!/usr/bin/env bash
# md-to-pdf.sh: convert a sastrakara Markdown source into a PDF.
#
# Usage: bash md-to-pdf.sh <file.md> [--force]
#
# The PDF is written next to the source (same name, .pdf). The route is
# Markdown -> styled HTML (pandoc, assets/pdf-style.css) -> PDF, printed by Chrome
# in headless mode, or by WeasyPrint when Chrome is not found. The HTML only
# lives in a temporary folder.
#
# The table of contents gets page numbers, and headings are numbered like in the
# DOCX (the Technical Appendix stays unnumbered). Chrome and Edge cannot number
# the contents themselves, so the PDF is printed once, the page of every heading
# is read from it (pdf-toc.py), and it is printed again with the numbers filled in.
#
# The print engine is the first of: $SASTRAKARA_CHROME, google-chrome, chromium,
# microsoft-edge and similar names on PATH, the macOS Chrome application
# ($SASTRAKARA_MAC_CHROME, default /Applications/Google Chrome.app/...), Chrome or
# Edge in the Windows program folders; then WeasyPrint. Chrome writes the PDF in a
# few seconds but may linger afterwards, so it is stopped once the file is complete.
# On Windows, run the script from Git Bash or WSL.
#
# An existing PDF is never overwritten without --force. Image links are checked
# as in md-to-docx.sh, so a document cannot pull local files or URLs into the PDF.
#
# Exit codes: 1 usage or missing tool, 2 target exists, 3 unsafe image, 5 diagram rendering failed.
set -euo pipefail

SCRIPT_DIRECTORY="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USAGE="Usage: bash $0 <file.md> [--force]"
SOURCE_MARKDOWN=""
FORCE_OVERWRITE=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --force) FORCE_OVERWRITE="yes" ;;
    --*) echo "✗ Unknown option: $1" >&2; echo "  $USAGE" >&2; exit 1 ;;
    *)
      if [ -n "$SOURCE_MARKDOWN" ]; then
        echo "✗ Only one Markdown file at a time." >&2; echo "  $USAGE" >&2; exit 1
      fi
      SOURCE_MARKDOWN="$1"
      ;;
  esac
  shift
done

if [ -z "$SOURCE_MARKDOWN" ] || [ ! -f "$SOURCE_MARKDOWN" ]; then
  echo "✗ Markdown source not found: '$SOURCE_MARKDOWN'" >&2
  echo "  $USAGE" >&2
  exit 1
fi

for TOOL in pandoc python3; do
  if ! command -v "$TOOL" >/dev/null 2>&1; then
    echo "✗ $TOOL is not installed. See https://pandoc.org/installing.html or https://www.python.org/downloads/" >&2
    exit 1
  fi
done

# The print engine: Chrome first, then WeasyPrint. Nothing is written without one.
CHROME=""
for CANDIDATE in "${SASTRAKARA_CHROME:-}" google-chrome google-chrome-stable chromium chromium-browser chrome \
  microsoft-edge microsoft-edge-stable msedge \
  "${SASTRAKARA_MAC_CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}" \
  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge" \
  "${PROGRAMFILES:-/c/Program Files}/Google/Chrome/Application/chrome.exe" \
  "/c/Program Files (x86)/Google/Chrome/Application/chrome.exe" \
  "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" \
  "${PROGRAMFILES:-/c/Program Files}/Microsoft/Edge/Application/msedge.exe"; do
  [ -n "$CANDIDATE" ] || continue
  if [ -x "$CANDIDATE" ] && [ -f "$CANDIDATE" ]; then CHROME="$CANDIDATE"; break; fi
  if CHROME="$(command -v "$CANDIDATE" 2>/dev/null)"; then break; fi
  CHROME=""
done
WEASYPRINT=""
if [ -z "$CHROME" ]; then
  WEASYPRINT="$(command -v weasyprint 2>/dev/null || true)"
fi
if [ -z "$CHROME" ] && [ -z "$WEASYPRINT" ]; then
  echo "✗ No PDF engine found. Install Google Chrome (https://www.google.com/chrome/), use Microsoft Edge, or install WeasyPrint (https://weasyprint.org/), then run again." >&2
  echo "  Your Markdown source is untouched." >&2
  exit 1
fi

SOURCE_DIRECTORY="$(cd -P "$(dirname "$SOURCE_MARKDOWN")" && pwd)"
TARGET_PDF="${SOURCE_MARKDOWN%.md}.pdf"

if [ -L "$TARGET_PDF" ] || [ -d "$TARGET_PDF" ]; then
  echo "✗ $TARGET_PDF is a symlink or directory; refusing to write through it." >&2
  exit 2
fi
if [ -e "$TARGET_PDF" ] && [ -z "$FORCE_OVERWRITE" ]; then
  echo "✗ $TARGET_PDF already exists." >&2
  echo "  Re-run with --force to overwrite, or rename the Markdown source (e.g. -v2)." >&2
  exit 2
fi

PANDOC_READER="markdown-raw_attribute-raw_html"

# Same guard as md-to-docx.sh: relative png/jpg inside the document's folder only.
PANDOC_JSON="$(pandoc --from "$PANDOC_READER" --to json -- "$SOURCE_MARKDOWN")"
printf '%s' "$PANDOC_JSON" | python3 -I "$SCRIPT_DIRECTORY/check-images.py" "$SOURCE_DIRECTORY"

TOC_TITLE_ARGUMENTS=()
if ! grep -qE '^toc-title:' "$SOURCE_MARKDOWN"; then
  if grep -qiE '^lang:[[:space:]]*"?id' "$SOURCE_MARKDOWN"; then
    TOC_TITLE_ARGUMENTS=(--metadata "toc-title=Daftar Isi")
  else
    TOC_TITLE_ARGUMENTS=(--metadata "toc-title=Table of Contents")
  fi
fi

WORK_TEMP="$(mktemp -d "${TMPDIR:-/tmp}/sastrakara-XXXXXX")"
RENDERED_MARKDOWN="$WORK_TEMP/rendered.md"
HTML_TEMP="$WORK_TEMP/document.html"
PDF_TEMP="$WORK_TEMP/output.pdf"
trap 'rm -rf "$WORK_TEMP"' EXIT

python3 -I "$SCRIPT_DIRECTORY/render-diagrams.py" "$SOURCE_MARKDOWN" "$WORK_TEMP" "$RENDERED_MARKDOWN"

pandoc \
  --from "$PANDOC_READER" \
  --to html5 --standalone --embed-resources --number-sections \
  --css "$(cd -P "$SCRIPT_DIRECTORY/../assets" && pwd)/pdf-style.css" \
  --metadata "pagetitle=$(basename "${SOURCE_MARKDOWN%.md}")" \
  --resource-path="$WORK_TEMP:$SOURCE_DIRECTORY" \
  --toc --toc-depth=2 \
  ${TOC_TITLE_ARGUMENTS[@]+"${TOC_TITLE_ARGUMENTS[@]}"} \
  --output "$HTML_TEMP" \
  -- "$RENDERED_MARKDOWN"

# Paths for the print engine: on Windows (Git Bash) it needs C:/... paths.
native_path() {
  if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi
}

ENGINE_LOG="$WORK_TEMP/engine.log"

# print_pdf <html> <pdf>: print one HTML file. Chrome is stopped as soon as the file is
# complete (its size no longer changes), because it can linger for minutes afterwards.
print_pdf() {
  local html="$1" out="$2" last=-1 size waited=0 pid url
  rm -f -- "$out"
  if [ -n "$CHROME" ]; then
    url="$(python3 -I -c 'import pathlib, sys; print(pathlib.Path(sys.argv[1]).as_uri())' "$(native_path "$html")")"
    "$CHROME" --headless --disable-gpu --no-pdf-header-footer \
      --user-data-dir="$(native_path "$WORK_TEMP")/chrome-profile" \
      --print-to-pdf="$(native_path "$out")" "$url" >"$ENGINE_LOG" 2>&1 &
    pid=$!
    while [ "$waited" -lt 240 ]; do
      sleep 0.5
      waited=$((waited + 1))
      if [ -s "$out" ]; then
        size="$(wc -c <"$out" | tr -d ' ')"
        [ "$size" = "$last" ] && break
        last="$size"
      elif ! kill -0 "$pid" 2>/dev/null; then
        break
      fi
    done
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  else
    "$WEASYPRINT" -q "$html" "$out" >"$ENGINE_LOG" 2>&1 || true
  fi
  [ -s "$out" ]
}

engine_failed() {
  echo "✗ The PDF engine produced no file. Nothing was written." >&2
  tail -n 5 "$ENGINE_LOG" >&2 || true
  exit 1
}

# WeasyPrint fills the page numbers itself (CSS); Chrome and Edge need the second pass.
PREPARE_FLAGS=()
[ -z "$CHROME" ] && PREPARE_FLAGS=(--native)
HTML_PREPARED="$WORK_TEMP/prepared.html"
TOC_ENTRIES="$(python3 -I "$SCRIPT_DIRECTORY/pdf-toc.py" prepare "$HTML_TEMP" "$HTML_PREPARED" ${PREPARE_FLAGS[@]+"${PREPARE_FLAGS[@]}"})"
HTML_TEMP="$HTML_PREPARED"

print_pdf "$HTML_TEMP" "$PDF_TEMP" || engine_failed

if [ -n "$CHROME" ] && [ "$TOC_ENTRIES" -gt 0 ]; then
  PAGES="$(python3 -I "$SCRIPT_DIRECTORY/pdf-toc.py" pages "$PDF_TEMP" 2>/dev/null || true)"
  if [ -z "$PAGES" ]; then
    echo "⚠ Could not read the page numbers from the PDF; the table of contents has none." >&2
    PAGES="{}"
  fi
  for PASS in 1 2 3; do
    printf '%s' "$PAGES" >"$WORK_TEMP/pages.json"
    python3 -I "$SCRIPT_DIRECTORY/pdf-toc.py" fill "$HTML_TEMP" "$WORK_TEMP/pages.json" "$WORK_TEMP/filled.html" >/dev/null
    mv -- "$WORK_TEMP/filled.html" "$HTML_TEMP"
    print_pdf "$HTML_TEMP" "$PDF_TEMP" || engine_failed
    NEW_PAGES="$(python3 -I "$SCRIPT_DIRECTORY/pdf-toc.py" pages "$PDF_TEMP" 2>/dev/null || true)"
    # Done when the numbers just printed match what the PDF now says.
    if [ "$PAGES" = "{}" ] || [ -z "$NEW_PAGES" ] || [ "$NEW_PAGES" = "$PAGES" ]; then break; fi
    PAGES="$NEW_PAGES"
  done
fi

mv -- "$PDF_TEMP" "$TARGET_PDF"

echo "✓ $TARGET_PDF"
echo "  engine: ${CHROME:-$WEASYPRINT}"
