import os
import unittest

from tests.helpers import TempProject, python


class InitTemplate(TempProject):
    def test_new_template_folder_has_the_slide_template(self):
        docs = os.path.join(self.project, "docs")
        result = python("init-template.py", docs, "--lang", "en")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.isfile(os.path.join(docs, "_template", "reference.pptx")))
        self.assertTrue(os.path.isfile(os.path.join(docs, "_template", "reference.docx")))

    def test_existing_template_folder_is_left_untouched(self):
        mine = self.write("docs/_template/reference.docx", "mine")
        result = python("init-template.py", os.path.join(self.project, "docs"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(os.listdir(os.path.dirname(mine))), ["reference.docx"])
        with open(mine) as handle:
            self.assertEqual(handle.read(), "mine")


if __name__ == "__main__":
    unittest.main()
