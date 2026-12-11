import os
import shutil
import unittest

from tests.helpers import SCRIPTS, TempProject, run

SCRIPT = os.path.join(SCRIPTS, "md-to-docx.sh")
DOCUMENT = "---\ntitle: Doc\nlang: id-ID\ntoc-title: Isi\n---\n\n# Satu\n\nIsi dokumen.\n"


class MdToDocx(TempProject):
    def test_document_with_its_own_toc_title_converts_under_the_system_bash(self):
        # macOS bash 3.2 treats an empty array as unset: the converter crashed when the document set toc-title.
        folder = os.path.join(self.project, "bin")
        os.makedirs(folder)
        for name in ("python3", "pandoc"):
            os.symlink(shutil.which(name), os.path.join(folder, name))
        source = os.path.join(self.project, "a.md")
        with open(source, "w", encoding="utf8") as handle:
            handle.write(DOCUMENT)
        result = run(["/bin/bash", SCRIPT, source], env={"PATH": folder + ":/usr/bin:/bin"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.project, "a.docx")))


if __name__ == "__main__":
    unittest.main()
