import os
import shutil
import unittest
import zipfile

from tests.helpers import ASSETS, SCRIPTS, TempProject, run

SCRIPT = os.path.join(SCRIPTS, "md-to-pptx.sh")
DECK = "---\ntitle: Deck\n---\n\n## One\n\n- a\n- b\n\n## Two\n\nShort text.\n\n## Three\n\n- c\n"


class MdToPptx(TempProject):
    def env(self, pandoc=True):
        folder = os.path.join(self.project, "bin")
        os.makedirs(folder, exist_ok=True)
        for name in ("python3", "pandoc") if pandoc else ("python3",):
            link = os.path.join(folder, name)
            if not os.path.lexists(link):
                os.symlink(shutil.which(name), link)
        return {"PATH": folder + ":/usr/bin:/bin"}

    def convert(self, source, *args, env=None):
        if env is None:
            env = self.env()
        return run(["bash", SCRIPT, source, *args], env=env)

    def slide_count(self, path):
        with zipfile.ZipFile(path) as archive:
            return len([n for n in archive.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml")])

    def test_one_slide_per_heading_plus_title_slide(self):
        source = self.write("docs/a.slides.md", DECK)
        result = self.convert(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.slide_count(os.path.join(self.project, "docs", "a.pptx")), 4)
        self.assertIn(os.path.join(ASSETS, "reference.pptx"), result.stdout)

    def test_project_template_is_used_when_present(self):
        mine = os.path.join(self.project, "docs", "_template", "reference.pptx")
        os.makedirs(os.path.dirname(mine))
        shutil.copyfile(os.path.join(ASSETS, "reference.pptx"), mine)
        source = self.write("docs/a.slides.md", DECK)
        result = self.convert(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(mine, result.stdout)

    def test_existing_pptx_refused_then_forced(self):
        source = self.write("docs/a.slides.md", DECK)
        target = self.write("docs/a.pptx", "mine")
        result = self.convert(source)
        self.assertEqual(result.returncode, 2)
        self.assertIn("a.pptx", result.stderr)
        with open(target) as handle:
            self.assertEqual(handle.read(), "mine")
        result = self.convert(source, "--force")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(zipfile.is_zipfile(target))

    def test_symlink_target_is_refused_even_with_force(self):
        source = self.write("docs/a.slides.md", DECK)
        os.symlink(source, os.path.join(self.project, "docs", "a.pptx"))
        result = self.convert(source, "--force")
        self.assertEqual(result.returncode, 2)
        self.assertIn("symlink", result.stderr)

    def test_icons_flag_without_value_explains_itself(self):
        source = self.write("docs/a.slides.md", DECK)
        result = self.convert(source, "--icons")
        self.assertEqual(result.returncode, 4)
        self.assertIn("--icons", result.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.project, "docs", "a.pptx")))
        self.assertEqual(self.convert(source, "--icons", "team").returncode, 0)

    def test_icons_from_front_matter_and_unknown_name(self):
        mine = os.path.join(self.project, "docs", "_template", "reference.pptx")
        os.makedirs(os.path.dirname(mine))
        shutil.copyfile(os.path.join(ASSETS, "slide-themes", "sage.pptx"), mine)
        source = self.write("docs/a.slides.md", DECK.replace("title: Deck", "title: Deck\nicons: team"))
        result = self.convert(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        with zipfile.ZipFile(os.path.join(self.project, "docs", "a.pptx")) as archive:
            self.assertIn('name="Art person head"', archive.read("ppt/slideLayouts/slideLayout1.xml").decode("utf8"))
        bad = self.write("docs/b.slides.md", DECK.replace("title: Deck", "title: Deck\nicons: rocket"))
        result = self.convert(bad)
        self.assertEqual(result.returncode, 4)
        self.assertIn("rocket", result.stderr)

    def test_missing_pandoc_exits_1_without_output(self):
        source = self.write("docs/a.slides.md", DECK)
        result = self.convert(source, env=self.env(pandoc=False))
        self.assertEqual(result.returncode, 1)
        self.assertIn("pandoc", result.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.project, "docs", "a.pptx")))

    def test_image_outside_folder_exits_3(self):
        self.write("secret.png", "x")
        source = self.write("docs/a.slides.md", DECK + "\n![x](../secret.png)\n")
        result = self.convert(source)
        self.assertEqual(result.returncode, 3)
        self.assertFalse(os.path.exists(os.path.join(self.project, "docs", "a.pptx")))

    def test_slide_that_breaks_the_limits_exits_4(self):
        source = self.write("docs/a.slides.md", "---\ntitle: D\n---\n\n## One\n\n" + "".join(f"- x{n}\n" for n in range(8)))
        result = self.convert(source)
        self.assertEqual(result.returncode, 4)
        self.assertIn("8 bullets", result.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.project, "docs", "a.pptx")))


if __name__ == "__main__":
    unittest.main()
