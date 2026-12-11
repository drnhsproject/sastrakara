# Document Template

This folder holds the templates used by the `sastrakara` skill. The files were
copied once when the first document was created, and you may edit them.

| File | Purpose |
|---|---|
| `document-skeleton.md` | **Content** template: the section order every document follows. |
| `reference.docx` | **Look** template for Word: fonts, heading colour, tables and page numbers. |

## Replacing them with a company template

1. Open the company template in Word and change its built-in styles: `Title`,
   `Subtitle`, `Heading 1–3`, `Body Text`, `First Paragraph`, `Compact`, `Table`,
   plus the header and footer.
2. Save it as `reference.docx` and overwrite the file in this folder.
3. Rebuild any DOCX that was never edited by hand with `md-to-docx.sh <file.md> --force`.

A custom cover page (logo, title box) does not travel through `reference.docx`.
