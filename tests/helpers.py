"""Shared helpers for the skill's tests: a temporary project and a command runner."""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.realpath(os.path.join(os.path.dirname(__file__), ".."))
SKILL = os.path.join(ROOT, "skills", "sastrakara")
SCRIPTS = os.path.join(SKILL, "scripts")
ASSETS = os.path.join(SKILL, "assets")


class TempProject(unittest.TestCase):
    """Each test gets an empty folder with a .git marker, removed afterwards."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.project = os.path.realpath(self._tmp.name)
        os.mkdir(os.path.join(self.project, ".git"))

    def write(self, relative, text="", binary=False):
        path = os.path.join(self.project, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb" if binary else "w", **({} if binary else {"encoding": "utf8"})) as handle:
            handle.write(text)
        return path


def run(args, env=None, cwd=None):
    """Run a command and return the finished process with text output."""
    merged = dict(os.environ)
    merged.update(env or {})
    return subprocess.run(args, capture_output=True, text=True, env=merged, cwd=cwd)


def python(script, *args, **kwargs):
    return run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args], **kwargs)
