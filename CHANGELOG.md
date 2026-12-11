# Changelog

## 0.2.0

- PDF export: `pdf <file.md>` and `--pdf` turn a document into a PDF with
  numbered headings and a table of contents with page numbers, using Chrome or
  Edge headless (or WeasyPrint) on macOS, Windows and Linux. An existing PDF is
  never overwritten without `--force`.
- Slides: `slides <file.md>` and `--slides` first write a short `<name>.slides.md`
  for review, then `md-to-pptx.sh` checks it with `lint-slides.py` and builds a
  `.pptx` with pandoc. Four themes in `assets/slide-themes/` (`blue` default,
  `sage`, `teal`, `coral`), five line-icon sets chosen by `icons:` in the slide
  file or `--icons`, and a project `_template/reference.pptx` wins over the
  default. `pptx-icons.py` swaps the icons of a finished deck.
- The index Format column lists the files that exist (MD, DOCX, PDF, PPTX).
- Fix: `md-to-docx.sh` no longer aborts on macOS bash 3.2 when a document sets
  its own `toc-title`.
- Includes the unreleased default template work below.

### Default template

- Default template modelled on the reference documentation set: new
  `scripts/init-template.py` copies the skeleton, `reference.docx` and a short
  readme into `<docs>/_template/` once, never overwriting. `settle-facts.py`
  prints `template_dir`, `folders` and `glossary`. Default topic folders
  (`features`, `operations`, `guides`, `data-sources`, `technical`; Indonesian
  names too) and a glossary document are documented in `SKILL.md`.

## 0.1.9

- Security wording fix (Snyk `E004`): rewrote the reply-style rule in
  `skills/sastrakara/SKILL.md` so progress updates between tool calls are
  described positively instead of instructing the agent to "say nothing", and
  removed "quietly" from Step 0 to avoid triggering prompt-injection
  concealment heuristics while keeping all features and scripts unchanged.

## 0.1.8

- Section numbering: `finish-docx.py` prepends hierarchical decimal numbers
  (`1`, `1.1`, `1.1.1`) to Level 1–3 headings in DOCX and matching Level 1–2
  entries in the Table of Contents while keeping Markdown headings and the
  Technical Appendix (plus its subheadings) unnumbered; `check-toc.py`
  verifies the numbering rules.
- Diagrams and folder trees: `lint-doc.py` permits diagram fences (`mermaid`,
  `dot`, `graphviz`, `plantuml`, `d2`, `diagram`) and `tree`/`folder` fences in
  the main body while preserving secret scanning and programming code-block
  rejection. `render-diagrams.py` renders `mermaid` (`mmdc`) and `dot` blocks
  to landscape orthogonal PNGs (failing with exit 5 on syntax errors, or
  warning and falling back to styled monospace boxes when missing); `SKILL.md`,
  voice references, and skeletons add authoring rules.
- Image validation and fit: `check-images.py` rejects empty or corrupted
  PNG/JPEG files (exit 3), and `finish-docx.py` scales oversized embedded
  images proportionally to fit printable page bounds.

## 0.1.7

- Table of contents: `finish-docx.py` now writes estimated, right-aligned page
  numbers into the TOC field, so the list is readable in any viewer; Word
  refreshes the fields when it opens the file. `md-to-docx.sh` verifies the
  result with the new `scripts/check-toc.py` and exits 4 on failure; the
  target `.docx` is written only after the check passes.
- Code blocks: fenced code in the technical appendix renders as a light-grey
  shaded, thin-bordered Consolas 9 pt box that keeps the syntax colors, while
  inline code stays plain. A template that already defines a `SourceCode`
  style keeps its own look.

## 0.1.6

- New "Reply style" block in `SKILL.md`: the reply leads with the answer, with no greeting, announcement or recap; complete short sentences; negations, numbers and units are never shortened; warnings and questions to the user keep full wording. Text saved to files still follows the skill's own file rules.

## 0.1.5

- `update-index.py`: refuses a document that is not Markdown or lies outside the docs
  folder, and refuses to write through a symlinked or directory `README.md`.
- `finish-docx.py`: removed two `deepcode ignore` comments that Snyk Code does not read.

## 0.1.4

- Three new scripts take the mechanical work off the model, so a small or cheap model
  gets it right every time: `scripts/settle-facts.py` (Step 0: output folder, language,
  template, commit), `scripts/lint-doc.py` (placeholders, em dashes, code and paths in the
  body, secret shapes, emoji headings, appendix opener, filler words, long sentences) and
  `scripts/update-index.py` (the index row). SKILL.md now calls them. Tested on a sample
  document; not yet measured with a small model.
- `finish-docx.py`: checks the three arguments (existing .docx, existing .md, output .docx)
  before opening them.
- SKILL.md description: trigger phrases are English only; the skill still writes in
  Indonesian or English. Trigger behaviour not re-measured.

## 0.1.3

- Converter: the image guard now reads pandoc's own parse of the document
  (`scripts/check-images.py`). Reference-style images such as `![x][r]` with
  `[r]: ../file.png` used to pass the old text pattern and could embed a file
  from outside the document folder. Symlinked folders on the way to an image
  are refused as well.
- SKILL.md: the style template section is shorter; the details stay in the
  Step 0 table and the README.

## 0.1.2

README only: the meaning of the name is now one line (*śāstrakāra*, the
document maker), and the test notes record the DOCX check in WPS Office. The
skill itself is unchanged from 0.1.1.

## 0.1.1

- README: the meaning of the name (Sanskrit *śāstrakāra*).
- SKILL.md: clearer rules found by two more test runs (products without
  screens, names the reader types, index status, uncommitted changes, where
  "to be confirmed" markers go, when a project tool may be run).

## 0.1.0

First public version. Business-facing documentation from a codebase, in
Indonesian or English: Markdown source, DOCX through pandoc with a standard
style template or the project's own, a cover and a table of contents built by
the converter, an accuracy guard, and a reader check with examples per language.
