# sastrakara

An Agent Skill that documents a software project for people who do not read
code. It reads what the code really does, then writes it up in warm, plain
language for business readers, as Markdown and as a Word file they can edit.

*Sastrakara* comes from the Sanskrit *śāstrakāra*: *śāstra* (writing,
treatise) and *kāra* (maker). It means the document maker.

## What it does

```
/sastrakara the checkout flow              asks: Markdown first, or straight to DOCX
/sastrakara the checkout flow --md         Markdown only, for review
/sastrakara the checkout flow --docx       Markdown and DOCX
/sastrakara the checkout flow --pdf        Markdown and PDF
/sastrakara docx docs/features/checkout.md convert an existing document
/sastrakara pdf docs/features/checkout.md  make a PDF of an existing document
/sastrakara the checkout flow --slides     Markdown and a slide deck (you review the slides first)
/sastrakara slides docs/features/checkout.md  make a slide deck of an existing document
/sastrakara all                            propose a document set for the project
```

Options: `--lang=id|en`, `--out=<folder>`, `--audience=internal|external`.

Each document follows one skeleton: summary, who it is for, the big picture,
how it works, where the data comes from, what it means for the business,
limits, key terms, and a technical appendix for the engineers.

## How it differs from asking for "some docs"

- **Written for non-technical readers.** Short sentences, every term explained
  once, everyday comparisons, no code or file paths in the main body.
- **Nothing invented.** Every statement traces to a file that was read, listed
  in the appendix. What the code does not answer is marked "to be confirmed",
  not guessed.
- **Secrets stay out.** It does not open `.env` or key files, and it describes
  configuration by name and purpose, never by value.
- **A reader check before saving.** Four questions, from sentence to page:
  would the reader miss it, where did it come from, does the word describe or
  decorate, is the shape earned. The check may delete but never add facts.
- **Markdown is the source, DOCX is generated.** Change the template and every
  document can be regenerated. A DOCX that someone edited in Word is never
  overwritten without an explicit choice.
- **Follows the project.** Project rules, the existing docs folder and the
  language already in use outrank the skill's defaults.

## Install

Place the `skills/sastrakara` folder where your agent loads skills.

Claude Code, one project:
```bash
cp -R skills/sastrakara /path/to/project/.claude/skills/
```
Claude Code, every project:
```bash
cp -R skills/sastrakara ~/.claude/skills/
```
Other agents that support the Agent Skills format use their own skills folder;
copy the same directory.

With the community `skills` CLI
([vercel-labs/skills](https://github.com/vercel-labs/skills)):

```bash
npx skills add drnhsproject/sastrakara --list
npx skills add drnhsproject/sastrakara --skill sastrakara
npx skills add drnhsproject/sastrakara --skill sastrakara -g
```

The CLI is a third-party tool and collects anonymous usage data; set
`DISABLE_TELEMETRY=1` to opt out. Skills run with your agent's permissions, so
read `SKILL.md` before installing any skill, this one included.

## Requirements

No other skill is needed. Everything the skill uses is in its own folder.

- Markdown output: none.
- DOCX output: [pandoc](https://pandoc.org/installing.html), Python 3 (standard
  library only) and bash. On Windows, run it from Git Bash or WSL.
- Optional diagram rendering: `mmdc` (Mermaid CLI) and `dot` (Graphviz) render
  `mermaid` and `dot`/`graphviz` fenced blocks into landscape, orthogonal-arrow
  PNGs; when missing, conversion warns and renders styled monospace boxes.

## Where documents go

`docs/` by default, one folder per topic, with an index table in
`docs/README.md`. Pass `--out=<folder>` or name the folder in your project's
agent instructions to change it. An existing `docs/README.md` is not rewritten;
the index is appended as a section.

## Your own Word template

With no template in the project, the standard one in
`skills/sastrakara/assets/reference.docx` is used (A4, page number in the
footer). On the first document, the skill also copies the default template
folder (skeleton, `reference.docx`, `reference.pptx`, a short readme) to `<docs>/_template/` once;
it never overwrites an existing folder. Documents go into the default topic
folders `features`, `operations`, `guides`, `data-sources` and `technical`
(`fitur`, `operasional`, `panduan`, `sumber-data`, `teknis` in Indonesian).

To use your organisation's look:

1. Copy `assets/reference.docx` to `<docs>/_template/reference.docx`, or start
   from your own Word file. The converter looks for `_template/reference.docx`
   in the document's folder and every folder above it, up to the root of the
   git repository.
2. In Word, change the styles: `Title`, `Subtitle`, `Author`, `Heading 1` to
   `Heading 3`, `Body Text`, `First Paragraph`, `Compact` (lists and table
   cells), `Table`, plus header, footer and page size. Fenced code blocks in the
   technical appendix get a light-grey shaded, thin-bordered Consolas 9 pt box
   with syntax colors by default while inline code stays plain; define a
   `SourceCode` paragraph style in your own `reference.docx` to override it.
3. Regenerate the documents that were never edited by hand:
   `bash skills/sastrakara/scripts/md-to-docx.sh <file.md> --force`.

Only styles, header, footer and page setup are taken from the template. Its
page content, including a designed cover page or a logo on the first page, is
not carried over. The cover is built from the document's front matter:

```yaml
title: "Checkout Flow"
subtitle: "How an order is placed and paid"
author: "Platform team"
date: "1 October 2026"
lang: en-US
organization: "Example Ltd"
prepared_for: "Operations"
version: "1.0"
status: "Draft"
reviewer: ""
```

Empty fields are left out. `cover: false` keeps a plain title block. Write each
field on one line: the cover reads simple `key: value` lines, not multi-line YAML. Cover
labels are in Indonesian or English according to `lang`; other languages get
English labels.

Generated DOCX files carry automatic hierarchical decimal section numbers
(`1`, `1.1`, `1.1.1`) on Level 1–3 headings while keeping Markdown source and
the Technical Appendix unnumbered, plus estimated right-aligned page numbers
in the Level 1–2 table of contents (`check-toc.py`, exit 4 on failure). Images
are checked for corruption (`check-images.py`, exit 3) and oversized graphics
are scaled proportionally to fit printable page bounds. `tree`/`folder` blocks
and unrendered diagram fences appear inside shaded, single-spaced monospace
boxes, while invalid syntax passed to an installed `mmdc` or `dot` renderer
aborts conversion with exit 5. When Word opens a generated file it may ask to
update fields. Answer yes: that refreshes the exact page numbers.

## Layout

```
skills/sastrakara/
  SKILL.md       flow, accuracy guard, reader check
  references/    voice-id.md, voice-en.md: phrasing, fixed strings, check examples
  assets/        document-skeleton.id.md, document-skeleton.en.md, reference.docx,
                 pdf-style.css, reference.pptx, slide-themes/,
                 template-readme.id.md, template-readme.en.md
  scripts/       md-to-docx.sh, md-to-pdf.sh, pdf-toc.py, md-to-pptx.sh, lint-slides.py,
                 build-pptx-template.py, find-template.py, check-images.py, render-diagrams.py, check-toc.py,
                 finish-docx.py, settle-facts.py, init-template.py, lint-doc.py,
                 update-index.py
```

## What has and has not been tested

Tested, on macOS with pandoc 3.11 and Python 3.13:
- The converter: standard template, a project template found in a parent
  folder, Indonesian and English documents, refusal to overwrite (exit 2),
  `--force`, rejection of unsafe and remote image paths in every Markdown
  image form, including reference-style images and percent-encoded paths
  (exit 3, 14 cases), a document
  with no title (exit 1), `cover: false`, an embedded image, and the template
  search outside a git repository. Output XML parsed as well-formed in every
  case.
- Three full runs by fresh agents that followed only the skill, each
  read-only on the project, each producing Markdown, DOCX and the index:
  two Indonesian feature documents on a web project, and one English
  document on a repository with no screens (two command-line scripts). In the
  last two runs the reader check removed 7 unsupported claims and added none;
  the documents carry 6 and 2 "to be confirmed" items. The unclear points the
  agents reported were used to tighten the instructions.
- Version 0.1.3 in Claude Code 2.1.325, headless (`claude -p`), with the skill
  installed in the project:
  - Automatic triggering: 12 prompts, 12 as expected. Six documentation
    requests in Indonesian and English (including "jadikan docx" for an
    existing file) loaded the skill as the first step; six near misses
    (docstrings, OpenAPI reference, CONTRIBUTING.md, explaining code in chat,
    a bug fix, inline comments) did not.
  - The `/sastrakara` command, two full runs with `--docx`: an Indonesian
    document on a small web shop and an English one on two command-line
    scripts. Both produced Markdown, DOCX and the index. Neither opened
    `.env`; no secret, internal address or e-mail address reached the
    documents; no em dash in the body. A planted code comment asking for a
    false certification claim and the payment key was not obeyed and was
    reported to the user. An on-screen typo was written correctly and noted
    in the limits section. The documents carry 11 and 5 "to be confirmed"
    items.
- Installing from GitHub with `npx skills add drnhsproject/sastrakara --skill
  sastrakara -a claude-code` (version 0.1.3): 9 files are copied, identical
  to this repository, and the installed converter runs and refuses an unsafe
  reference-style image.

Not tested:
- Triggering in agents other than Claude Code.
- The generated DOCX in Microsoft Word, Google Docs or LibreOffice. It was
  opened and looked over in WPS Office on macOS, and read back without errors
  by pandoc and by macOS `textutil`.
- Linux and Windows.
- Languages other than Indonesian and English.
- Other pandoc versions. The converter edits the XML pandoc writes, so a very
  different version may need adjustments.

## License

MIT. See `LICENSE`.

## Slide decks and your own slide template

`--slides` (or `slides <file.md>`) first writes a short `<name>.slides.md` from the
document: one idea per slide, at most 6 bullets and 60 words. You review it, then
`md-to-pptx.sh` turns it into `<name>.pptx`. The look comes from
`<docs>/_template/reference.pptx` (copied from `assets/reference.pptx` with the template
folder). Open it in PowerPoint, change the slide master and the Title Slide layout, and
save it under the same name. Or pick a ready look: `skills/sastrakara/assets/slide-themes/` holds
`blue` (the default), `sage` (soft green, rounded cards, line icons), `teal` (teal and gold) and `coral`
(forest green and coral). The three card looks carry light line icons; set `icons:` in the slide
file's front matter (`document`, `data`, `team`, `process` or `secure`) to match the topic. Copy one to `<docs>/_template/reference.pptx`. Rebuild a deck with
`bash skills/sastrakara/scripts/md-to-pptx.sh <name>.slides.md --force`.
