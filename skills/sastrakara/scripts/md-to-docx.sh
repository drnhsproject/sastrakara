#!/usr/bin/env bash
# md-to-docx.sh: convert a sastrakara Markdown source into an editable DOCX.
#
# Usage: bash md-to-docx.sh <file.md> [--force] [--template <file.docx>]
#
# The DOCX is written next to the source (same name, .docx).
#
# Style template, first match wins:
#   1. --template <file.docx>
#   2. _template/reference.docx in the document's folder or any folder above it,
#      up to the project root (the folder that holds .git); outside a git
#      repository, only the document's folder and its parent
#   3. the standard template shipped with this skill (assets/reference.docx)
#
# An existing DOCX is never overwritten without --force, because someone may have
# edited it in Word. Image links are checked (see below) so a document cannot pull
# local files (for example .env) or remote URLs into the DOCX.
#
# Exit codes: 1 usage or missing tool, 2 target exists, 3 unsafe image, 4 TOC check failed, 5 diagram rendering failed.
set -euo pipefail

SCRIPT_DIRECTORY="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USAGE="Usage: bash $0 <file.md> [--force] [--template <file.docx>]"
SOURCE_MARKDOWN=""
FORCE_OVERWRITE=""
REFERENCE_DOCX=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --force) FORCE_OVERWRITE="yes" ;;
    --template)
      shift
      REFERENCE_DOCX="${1:-}"
      if [ -z "$REFERENCE_DOCX" ] || [ ! -f "$REFERENCE_DOCX" ]; then
        echo "✗ Template not found: '$REFERENCE_DOCX'" >&2
        exit 1
      fi
      ;;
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

SOURCE_DIRECTORY="$(cd -P "$(dirname "$SOURCE_MARKDOWN")" && pwd)"

if [ -z "$REFERENCE_DOCX" ]; then
  # Outside a git repository there is no project root to stop at, so only the
  # document's folder and its parent are searched.
  if git -C "$SOURCE_DIRECTORY" rev-parse --show-toplevel >/dev/null 2>&1; then
    SEARCH_LEVELS=64
  else
    SEARCH_LEVELS=2
  fi
  SEARCH_DIRECTORY="$SOURCE_DIRECTORY"
  while [ "$SEARCH_LEVELS" -gt 0 ]; do
    if [ -f "$SEARCH_DIRECTORY/_template/reference.docx" ]; then
      REFERENCE_DOCX="$SEARCH_DIRECTORY/_template/reference.docx"
      break
    fi
    if [ -e "$SEARCH_DIRECTORY/.git" ] || [ "$SEARCH_DIRECTORY" = "/" ]; then
      break
    fi
    SEARCH_DIRECTORY="$(dirname "$SEARCH_DIRECTORY")"
    SEARCH_LEVELS=$((SEARCH_LEVELS - 1))
  done
fi
if [ -z "$REFERENCE_DOCX" ]; then
  REFERENCE_DOCX="$(cd -P "$SCRIPT_DIRECTORY/../assets" && pwd)/reference.docx"
fi
if [ ! -f "$REFERENCE_DOCX" ]; then
  echo "✗ Template not found: $REFERENCE_DOCX" >&2
  exit 1
fi

TARGET_DOCX="${SOURCE_MARKDOWN%.md}.docx"

if [ -L "$TARGET_DOCX" ] || [ -d "$TARGET_DOCX" ]; then
  echo "✗ $TARGET_DOCX is a symlink or directory; refusing to write through it." >&2
  exit 2
fi

if [ -e "$TARGET_DOCX" ] && [ -z "$FORCE_OVERWRITE" ]; then
  echo "✗ $TARGET_DOCX already exists and may contain manual edits." >&2
  echo "  Re-run with --force to overwrite, or rename the Markdown source (e.g. -v2)." >&2
  exit 2
fi

PANDOC_READER="markdown-raw_attribute-raw_html"

# pandoc's --sandbox blocks all image embedding, so an explicit guard replaces it:
# every image target must be a relative png/jpg/jpeg inside the document's own folder
# (no URL, no absolute path, no "..", no symlink). The guard reads pandoc's own parse
# of the document, so reference-style images are checked too. Anything else aborts.
PANDOC_JSON="$(pandoc --from "$PANDOC_READER" --to json -- "$SOURCE_MARKDOWN")"
printf '%s' "$PANDOC_JSON" | python3 -I "$SCRIPT_DIRECTORY/check-images.py" "$SOURCE_DIRECTORY"

# Heading of the table of contents: the document's own toc-title wins, otherwise it
# follows the document language.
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
PANDOC_TEMP="$WORK_TEMP/pandoc.docx"
FINAL_TEMP="$WORK_TEMP/output.docx"
trap 'rm -rf "$WORK_TEMP"' EXIT

python3 -I "$SCRIPT_DIRECTORY/render-diagrams.py" "$SOURCE_MARKDOWN" "$WORK_TEMP" "$RENDERED_MARKDOWN"

pandoc \
  --from "$PANDOC_READER" \
  --to docx \
  --reference-doc="$REFERENCE_DOCX" \
  --resource-path="$WORK_TEMP:$SOURCE_DIRECTORY" \
  --toc --toc-depth=2 \
  ${TOC_TITLE_ARGUMENTS[@]+"${TOC_TITLE_ARGUMENTS[@]}"} \
  --output "$PANDOC_TEMP" \
  -- "$RENDERED_MARKDOWN"

# Cover page and table of contents (see finish-docx.py).
python3 -I "$SCRIPT_DIRECTORY/finish-docx.py" "$PANDOC_TEMP" "$SOURCE_MARKDOWN" "$FINAL_TEMP" --template "$REFERENCE_DOCX"

if ! TOC_CHECK_OUTPUT="$(python3 -I "$SCRIPT_DIRECTORY/check-toc.py" "$FINAL_TEMP" 2>&1)"; then
  printf '%s\n' "$TOC_CHECK_OUTPUT" >&2
  echo "✗ Table of contents check failed for $TARGET_DOCX" >&2
  exit 4
fi

mv -- "$FINAL_TEMP" "$TARGET_DOCX"

echo "✓ $TARGET_DOCX"
echo "  template: $REFERENCE_DOCX"
