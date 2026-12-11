import json
import os
import subprocess
import unittest

from tests.helpers import TempProject, python

CANNED_PDF = (
    b"%PDF-1.4\n1 0 obj\n<</Type /Pages\n/Count 3\n/Kids [3 0 R 4 0 R 5 0 R]>>\nendobj\n"
    b"3 0 obj\n<</Type /Page /Parent 1 0 R>>\nendobj\n4 0 obj\n<</Type /Page /Parent 1 0 R>>\nendobj\n"
    b"5 0 obj\n<</Type /Page /Parent 1 0 R>>\nendobj\n"
    b"6 0 obj\n<</one [4 0 R /XYZ 0 800 0]\n/two [5 0 R /XYZ 0 700 0]\n/a#20b [3 0 R /XYZ 0 1 0]>>\nendobj\n%%EOF\n"
)

DOC = "---\ntitle: T\n---\n\n# One\n\ntext\n\n# Two\n\n## Sub\n\ntext\n\n# Technical Appendix\n\n## Detail\n\ntext\n"


class PdfToc(TempProject):
    def html(self, doc=DOC):
        source = self.write("a.md", doc)
        out = os.path.join(self.project, "a.html")
        subprocess.run(["pandoc", "-f", "markdown", "-t", "html5", "--standalone", "--toc", "--toc-depth=2",
                        "--number-sections", "-o", out, source], check=True)
        return out

    def test_prepare_unnumbers_the_appendix_and_adds_slots(self):
        raw = self.html()
        out = os.path.join(self.project, "b.html")
        result = python("pdf-toc.py", "prepare", raw, out)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "5")
        text = open(out, encoding="utf8").read()
        self.assertEqual(text.count('class="toc-page"'), 5)
        self.assertRegex(text, r'<h1 id="technical-appendix">Technical Appendix</h1>')
        self.assertRegex(text, r'<h2 id="detail">Detail</h2>')
        self.assertIn('data-number="2"', text)  # numbered body headings keep their numbers

    def test_pages_reads_named_destinations(self):
        pdf = os.path.join(self.project, "c.pdf")
        open(pdf, "wb").write(CANNED_PDF)
        result = python("pdf-toc.py", "pages", pdf)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"one": 2, "two": 3, "a b": 1})

    def test_pages_exit_3_when_pdf_has_no_destinations(self):
        pdf = os.path.join(self.project, "d.pdf")
        open(pdf, "wb").write(b"%PDF-1.4\n%%EOF\n")
        self.assertEqual(python("pdf-toc.py", "pages", pdf).returncode, 3)

    def test_fill_writes_numbers_and_empties_unknown_slots(self):
        raw = self.html()
        prepared = os.path.join(self.project, "b.html")
        python("pdf-toc.py", "prepare", raw, prepared)
        pages = os.path.join(self.project, "p.json")
        json.dump({"one": 2, "two": 3}, open(pages, "w"))
        out = os.path.join(self.project, "e.html")
        result = python("pdf-toc.py", "fill", prepared, pages, out)
        self.assertEqual(result.stdout.strip(), "2")
        text = open(out, encoding="utf8").read()
        self.assertIn('data-href="#one">2</span>', text)
        self.assertIn('data-href="#two">3</span>', text)
        self.assertIn('data-href="#sub"></span>', text)
        self.assertNotIn(">00<", text)


if __name__ == "__main__":
    unittest.main()
