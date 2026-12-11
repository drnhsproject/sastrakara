import os

from tests.helpers import ASSETS, TempProject, python


class FindTemplate(TempProject):
    def test_project_template_wins(self):
        mine = self.write("docs/_template/reference.pptx", "x")
        doc = self.write("docs/features/a.md", "# A\n")
        result = python("find-template.py", doc, "reference.pptx")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), mine)

    def test_bundled_template_is_the_fallback(self):
        doc = self.write("docs/features/a.md", "# A\n")
        result = python("find-template.py", doc, "reference.docx")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), os.path.join(ASSETS, "reference.docx"))

    def test_symlinked_document_uses_the_link_folder(self):
        mine = self.write("docs/_template/reference.pptx", "x")
        real = self.write("elsewhere/a.md", "# A\n")
        link = os.path.join(self.project, "docs", "a.md")
        os.symlink(real, link)
        result = python("find-template.py", link, "reference.pptx")
        self.assertEqual(result.stdout.strip(), mine)

    def test_nothing_found_exits_1(self):
        doc = self.write("docs/a.md", "# A\n")
        result = python("find-template.py", doc, "no-such-template.xyz")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.strip(), "")


if __name__ == "__main__":
    import unittest
    unittest.main()
