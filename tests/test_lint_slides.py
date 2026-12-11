import os
import unittest

from tests.helpers import TempProject, python

GOOD = "---\ntitle: Deck\n---\n\n## One\n\n- a\n- b\n\n## Two\n\nShort text.\n"


class LintSlides(TempProject):
    def lint(self, text):
        return python("lint-slides.py", self.write("d.slides.md", text))

    def test_valid_file_passes(self):
        result = self.lint(GOOD)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("✓", result.stdout)

    def test_missing_title_fails(self):
        result = self.lint("---\nauthor: x\n---\n\n## One\n\n- a\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("title", result.stderr)

    def test_text_before_first_heading_fails(self):
        result = self.lint("---\ntitle: Deck\n---\n\nLoose text.\n\n## One\n\n- a\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no ## heading", result.stderr)

    def test_too_many_bullets_fails(self):
        result = self.lint("---\ntitle: D\n---\n\n## One\n\n" + "".join(f"- item {n}\n" for n in range(7)))
        self.assertEqual(result.returncode, 1)
        self.assertIn("7 bullets", result.stderr)

    def test_too_many_words_fails(self):
        result = self.lint("---\ntitle: D\n---\n\n## One\n\n" + " ".join(["word"] * 61) + "\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("61 words", result.stderr)

    def test_speaker_notes_do_not_count(self):
        notes = "::: notes\n" + " ".join(["word"] * 100) + "\n:::\n"
        self.assertEqual(self.lint("---\ntitle: D\n---\n\n## One\n\n- a\n\n" + notes).returncode, 0)

    def fails(self, text, message):
        result = self.lint(text)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(message, result.stderr)

    def test_tilde_fence_hides_fake_headings(self):
        text = "---\ntitle: D\n---\n\n## One\n\n~~~\n## fake\n" + "".join(f"- x{n}\n" for n in range(8)) + "~~~\n"
        self.assertEqual(self.lint(text).returncode, 0)

    def test_code_lines_are_not_bullets_but_words_count(self):
        code = "```\n" + "".join(f"- x{n}\n" for n in range(7)) + "```\n"
        self.assertEqual(self.lint("---\ntitle: D\n---\n\n## One\n\n" + code).returncode, 0)
        long_code = "```\n" + " ".join(["w"] * 70) + "\n```\n"
        self.fails("---\ntitle: D\n---\n\n## One\n\n" + long_code, "words")

    def test_unclosed_front_matter(self):
        self.fails("---\ntitle: D\n\n## One\n\n- a\n", "front matter is not closed")

    def test_bom_is_accepted(self):
        path = self.write("bom.slides.md", "\ufeff" + GOOD)
        self.assertEqual(python("lint-slides.py", path).returncode, 0)

    def test_invalid_utf8_exits_2(self):
        path = self.write("bad.slides.md", b"---\ntitle: D\n---\n\n## One\n\n\xff\xfe\n", binary=True)
        result = python("lint-slides.py", path)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)

    def test_empty_title_and_empty_heading(self):
        self.fails('---\ntitle: ""\n---\n\n## One\n\n- a\n', "title")
        self.fails("---\ntitle: D\n---\n\n##\n\n- a\n", "empty heading")

    def test_unclosed_and_nested_notes(self):
        self.fails("---\ntitle: D\n---\n\n## One\n\n::: notes\nstill open\n", "unclosed")
        nested = "---\ntitle: D\n---\n\n## One\n\n- a\n\n::: notes\n::: columns\ntext\n:::\nmore\n:::\n\n## Two\n\n- b\n"
        self.assertEqual(self.lint(nested).returncode, 0)

    def test_missing_file_exits_2(self):
        self.assertEqual(python("lint-slides.py", os.path.join(self.project, "none.md")).returncode, 2)


if __name__ == "__main__":
    unittest.main()
