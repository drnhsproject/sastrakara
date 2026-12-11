#!/usr/bin/env bash
# md-to-pptx.sh: convert a reviewed slide Markdown file into an editable PPTX deck.
#
# Usage: bash md-to-pptx.sh <name>.slides.md [--force] [--icons document|data|team|process|secure]
#
# The deck is written next to the source as <name>.pptx. A `##` heading starts a
# slide; the front matter gives the title slide. The slide file is checked first
# (lint-slides.py: a title, at most 6 bullets and 60 words per slide).
#
# Style template, first match wins:
#   1. _template/reference.pptx in the document's folder or any folder above it,
#      up to the project root (the folder that holds .git)
#   2. the standard template shipped with this skill (assets/reference.pptx)
#
# Line-art icons: the theme's icons are swapped for ones that fit the topic, from `--icons` or the
# `icons:` line in the slide file's front matter (default: document). Themes without art ignore it.
#
# An existing PPTX is never overwritten without --force, because someone may have
# edited it in PowerPoint. Image links are checked as in md-to-docx.sh.
#
# Exit codes: 1 usage or missing tool, 2 target exists, 3 unsafe image,
# 4 the slide file breaks the limits or the icon name is unknown, 5 diagram rendering failed.
set -euo pipefail

SCRIPT_DIRECTORY="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USAGE="Usage: bash $0 <name>.slides.md [--force] [--icons document|data|team|process|secure]"
ICONS=""
SOURCE_MARKDOWN=""
FORCE_OVERWRITE=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --force) FORCE_OVERWRITE="yes" ;;
    --icons)
      if [ "$#" -lt 2 ]; then
        echo "✗ --icons needs a value: document, data, team, process or secure." >&2; exit 4
      fi
      shift; ICONS="$1" ;;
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
  echo "✗ Slide Markdown not found: '$SOURCE_MARKDOWN'" >&2
  echo "  $USAGE" >&2
  exit 1
fi

for TOOL in pandoc python3; do
  if ! command -v "$TOOL" >/dev/null 2>&1; then
    echo "✗ $TOOL is not installed. See https://pandoc.org/installing.html or https://www.python.org/downloads/" >&2
    exit 1
  fi
done

SOURCE_DIRECTORY="$(cd -P "$(dirname "$SOURCE_MARKDOWN")" && pwd)"
BASE_NAME="${SOURCE_MARKDOWN%.md}"
BASE_NAME="${BASE_NAME%.slides}"
TARGET_PPTX="$BASE_NAME.pptx"

if [ -L "$TARGET_PPTX" ] || [ -d "$TARGET_PPTX" ]; then
  echo "✗ $TARGET_PPTX is a symlink or directory; refusing to write through it." >&2
  exit 2
fi
if [ -e "$TARGET_PPTX" ] && [ -z "$FORCE_OVERWRITE" ]; then
  echo "✗ $TARGET_PPTX already exists and may contain manual edits." >&2
  echo "  Re-run with --force to overwrite, or rename the Markdown source (e.g. -v2)." >&2
  exit 2
fi

PANDOC_READER="markdown-raw_attribute-raw_html"

# Same guard as md-to-docx.sh: relative png/jpg inside the document's folder only.
PANDOC_JSON="$(pandoc --from "$PANDOC_READER" --to json -- "$SOURCE_MARKDOWN")"
printf '%s' "$PANDOC_JSON" | python3 -I "$SCRIPT_DIRECTORY/check-images.py" "$SOURCE_DIRECTORY"

if ! python3 -I "$SCRIPT_DIRECTORY/lint-slides.py" "$SOURCE_MARKDOWN"; then
  echo "✗ Fix the slide file, then run again. Nothing was written." >&2
  exit 4
fi

if [ -z "$ICONS" ]; then
  ICONS="$(awk 'NR == 1 && $0 !~ /^---[ \t\r]*$/ { exit }
    NR > 1 && /^(---|\.\.\.)[ \t\r]*$/ { exit }
    /^icons:/ { sub(/^icons:[ \t]*/, ""); gsub(/["'"'"' \t\r]/, ""); print; exit }' "$SOURCE_MARKDOWN")"
fi
ICONS="${ICONS:-document}"
case "$ICONS" in
  document|data|team|process|secure) ;;
  *) echo "✗ Unknown icon set '$ICONS'. Choose one of: document, data, team, process, secure." >&2; exit 4 ;;
esac

REFERENCE_PPTX="$(python3 -I "$SCRIPT_DIRECTORY/find-template.py" "$SOURCE_MARKDOWN" reference.pptx)"

WORK_TEMP="$(mktemp -d "${TMPDIR:-/tmp}/sastrakara-XXXXXX")"
RENDERED_MARKDOWN="$WORK_TEMP/rendered.md"
PPTX_TEMP="$WORK_TEMP/output.pptx"
trap 'rm -rf "$WORK_TEMP"' EXIT

python3 -I "$SCRIPT_DIRECTORY/render-diagrams.py" "$SOURCE_MARKDOWN" "$WORK_TEMP" "$RENDERED_MARKDOWN"

pandoc \
  --from "$PANDOC_READER" \
  --to pptx --slide-level=2 \
  --reference-doc="$REFERENCE_PPTX" \
  --resource-path="$WORK_TEMP:$SOURCE_DIRECTORY" \
  --output "$PPTX_TEMP" \
  -- "$RENDERED_MARKDOWN"

python3 -I "$SCRIPT_DIRECTORY/pptx-icons.py" "$PPTX_TEMP" "$ICONS" >/dev/null

mv -- "$PPTX_TEMP" "$TARGET_PPTX"

echo "✓ $TARGET_PPTX"
echo "  template: $REFERENCE_PPTX"
