import os
import shutil
import stat
import time
import unittest

from tests.helpers import SCRIPTS, TempProject, run
from tests.test_pdf_toc import CANNED_PDF

SCRIPT = os.path.join(SCRIPTS, "md-to-pdf.sh")
STUB = "#!/bin/sh\nfor a in \"$@\"; do case \"$a\" in --print-to-pdf=*) out=\"${a#--print-to-pdf=}\";; esac; done\nprintf '%%PDF-stub' > \"$out\"\n"
DOC = "---\ntitle: Test\nlang: en\n---\n\n# Heading\n\nSome text.\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"


class MdToPdf(TempProject):
    def bin(self, pandoc=True, engine=True):
        folder = os.path.join(self.project, "bin")
        os.makedirs(folder, exist_ok=True)
        os.symlink(shutil.which("python3"), os.path.join(folder, "python3"))
        if pandoc:
            os.symlink(shutil.which("pandoc"), os.path.join(folder, "pandoc"))
        if engine:
            stub = os.path.join(folder, "chromium")
            with open(stub, "w") as handle:
                handle.write(STUB)
            os.chmod(stub, os.stat(stub).st_mode | stat.S_IXUSR)
        return {"PATH": folder + ":/usr/bin:/bin", "SASTRAKARA_MAC_CHROME": "/nonexistent"}

    def read(self, path):
        with open(path) as handle:
            return handle.read()

    def convert(self, doc, *args, **env):
        return run(["bash", SCRIPT, doc, *args], env=env)

    def test_creates_pdf_beside_source(self):
        doc = self.write("docs/a.md", DOC)
        result = self.convert(doc, **self.bin())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.isfile(doc[:-3] + ".pdf"))
        self.assertEqual(sorted(os.listdir(os.path.join(self.project, "docs"))), ["a.md", "a.pdf"])

    def test_weasyprint_used_when_no_chrome_and_path_has_spaces(self):
        doc = self.write("my docs/n o.md", "# No front matter\n\ntext\n")
        env = self.bin(engine=False)
        stub = os.path.join(self.project, "bin", "weasyprint")
        with open(stub, "w") as handle:
            handle.write("#!/bin/sh\nprintf X > \"$3\"\n")
        os.chmod(stub, 0o755)
        result = self.convert(doc, **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.isfile(doc[:-3] + ".pdf"))

    def test_toc_title_in_front_matter_works_under_system_bash(self):
        doc = self.write("docs/b.md", "---\ntitle: T\ntoc-title: Contents\n---\n\n# H\n\ntext\n")
        result = run(["/bin/bash", SCRIPT, doc], env=self.bin())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.isfile(doc[:-3] + ".pdf"))

    def test_engine_failure_shows_its_message_and_exits_1(self):
        doc = self.write("docs/c.md", DOC)
        env = self.bin()
        stub = os.path.join(self.project, "bin", "chromium")
        with open(stub, "w") as handle:
            handle.write("#!/bin/sh\necho 'profile locked' >&2\nexit 1\n")
        result = self.convert(doc, **env)
        self.assertEqual(result.returncode, 1)
        self.assertIn("profile locked", result.stderr)
        self.assertFalse(os.path.exists(doc[:-3] + ".pdf"))

    def test_toc_gets_page_numbers_and_lingering_engine_is_stopped(self):
        doc = self.write("docs/t.md", "---\ntitle: T\n---\n\n# One\n\ntext\n\n# Two\n\ntext\n")
        canned = self.write("canned.pdf", CANNED_PDF, binary=True)
        kept = os.path.join(self.project, "kept.html")
        env = self.bin()
        stub = os.path.join(self.project, "bin", "chromium")
        with open(stub, "w") as handle:
            handle.write("#!/bin/sh\nfor a in \"$@\"; do case \"$a\" in --print-to-pdf=*) o=\"${a#--print-to-pdf=}\";; file://*) u=\"${a#file://}\";; esac; done\n"
                         "cp \"$u\" \"$KEPT\"; cp \"$CANNED\" \"$o\"; exec sleep 60\n")
        env.update({"KEPT": kept, "CANNED": canned})
        started = time.time()
        result = self.convert(doc, **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLess(time.time() - started, 30)
        text = self.read(kept)
        self.assertIn('data-href="#one">2</span>', text)
        self.assertIn('data-href="#two">3</span>', text)

    def test_existing_pdf_refused_then_forced(self):
        doc = self.write("docs/a.md", DOC)
        pdf = self.write("docs/a.pdf", "mine")
        env = self.bin()
        result = self.convert(doc, **env)
        self.assertEqual(result.returncode, 2)
        self.assertIn("a.pdf", result.stderr)
        self.assertEqual(self.read(pdf), "mine")
        result = self.convert(doc, "--force", **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read(pdf), "%PDF-stub")

    def test_no_engine_exits_1_without_output(self):
        doc = self.write("docs/a.md", DOC)
        result = self.convert(doc, **self.bin(engine=False))
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stderr, "Chrome|WeasyPrint")
        self.assertFalse(os.path.exists(doc[:-3] + ".pdf"))

    def test_no_pandoc_exits_1_without_output(self):
        doc = self.write("docs/a.md", DOC)
        result = self.convert(doc, **self.bin(pandoc=False))
        self.assertEqual(result.returncode, 1)
        self.assertIn("pandoc", result.stderr)
        self.assertFalse(os.path.exists(doc[:-3] + ".pdf"))

    def test_image_outside_folder_exits_3(self):
        self.write("secret.png", "x")
        doc = self.write("docs/a.md", DOC + "\n![x](../secret.png)\n")
        result = self.convert(doc, **self.bin())
        self.assertEqual(result.returncode, 3)
        self.assertFalse(os.path.exists(doc[:-3] + ".pdf"))


if __name__ == "__main__":
    unittest.main()
