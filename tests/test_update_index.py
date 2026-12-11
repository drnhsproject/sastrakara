import os
import unittest

from tests.helpers import TempProject, python

DOC = "---\ntitle: Checkout\nlang: en\ndate: 1 January 2026\n---\n\n# Checkout\n"


class UpdateIndex(TempProject):
    def row(self, *beside, status="draft"):
        doc = self.write("docs/features/checkout.md", DOC)
        for extension in beside:
            self.write("docs/features/checkout." + extension, "x")
        docs = os.path.join(self.project, "docs")
        result = python("update-index.py", docs, doc, "--readers", "Managers", "--status", status)
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(os.path.join(docs, "README.md"), encoding="utf8") as handle:
            lines = [l for l in handle.read().splitlines() if "checkout.md" in l]
        self.assertEqual(len(lines), 1)
        return [c.strip() for c in lines[0].strip("|").split("|")]

    def test_all_formats_in_order(self):
        cells = self.row("pptx", "pdf", "docx", status="docx")
        self.assertEqual(cells[3], "MD, DOCX, PDF, PPTX")

    def test_markdown_only_draft(self):
        self.assertEqual(self.row()[3], "MD")

    def test_pdf_only_draft(self):
        self.assertEqual(self.row("pdf")[3], "MD, PDF")

    def test_docx_status_without_file_still_lists_docx(self):
        self.assertEqual(self.row(status="docx")[3], "MD, DOCX")


if __name__ == "__main__":
    unittest.main()
