"""Exercise source admission against disposable real Git histories."""

import copy
from pathlib import Path
import subprocess
import tempfile
import unittest

from check_source import check_repository, SourceMismatch


class SourceCheckTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="flexprice-compat-source-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.run_git("init", "--quiet")
        (self.root / "provider.go").write_text("package provider\n", encoding="utf-8")
        self.run_git("add", "provider.go")
        self.run_git(
            "-c", "user.name=Source Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "--quiet", "-m", "test: upstream fixture",
        )
        self.baseline = self.run_git("rev-parse", "HEAD")
        (self.root / "compat").mkdir()
        (self.root / "compat" / "README.md").write_text("Source contract\n", encoding="utf-8")
        self.manifest = {
            "schema_version": 1,
            "source_provenance": {
                "revision": self.baseline,
                "tree": self.run_git("rev-parse", "HEAD^{tree}"),
            },
            "upstream_files": [{
                "path": "provider.go",
                "git_blob_sha": self.run_git("rev-parse", "HEAD:provider.go"),
            }],
            "allowed_control_paths": ["compat/README.md"],
            "patches": [],
        }

    def run_git(self, *arguments):
        return subprocess.check_output(
            ["git", "-C", str(self.root), *arguments], text=True,
        ).strip()

    def test_accepts_bounded_controls_before_and_after_commit(self):
        result = check_repository(self.root, self.manifest)
        self.assertEqual(result["changed_control_paths"], ["compat/README.md"])
        self.assertFalse(result["provider_behavior_qualified"])
        self.run_git("add", "compat/README.md")
        self.run_git(
            "-c", "user.name=Source Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "--quiet", "-m", "docs: compatibility control",
        )
        self.assertEqual(check_repository(self.root, self.manifest)["provider_patch_count"], 0)

    def test_rejects_changed_or_missing_upstream_bytes(self):
        for contents in ["package wrong\n", None]:
            with self.subTest(contents=contents):
                path = self.root / "provider.go"
                if contents is None:
                    path.unlink()
                else:
                    path.write_text(contents, encoding="utf-8")
                with self.assertRaises(SourceMismatch):
                    check_repository(self.root, self.manifest)

    def test_rejects_undeclared_untracked_and_committed_files(self):
        (self.root / "unexpected.go").write_text("package unexpected\n", encoding="utf-8")
        with self.assertRaisesRegex(SourceMismatch, "undeclared source delta"):
            check_repository(self.root, self.manifest)
        self.run_git("add", "unexpected.go")
        self.run_git(
            "-c", "user.name=Source Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "--quiet", "-m", "test: unexpected source",
        )
        with self.assertRaisesRegex(SourceMismatch, "undeclared source delta"):
            check_repository(self.root, self.manifest)

    def test_rejects_invalid_identity_and_path_declarations(self):
        cases = [
            ("schema", lambda value: value.update(schema_version=2)),
            ("revision", lambda value: value["source_provenance"].update(revision="0" * 40)),
            ("tree", lambda value: value["source_provenance"].update(tree="a" * 40)),
            ("missing revision", lambda value: value["source_provenance"].update(revision="a" * 40)),
            ("patch", lambda value: value.update(patches=["unreviewed.patch"])),
            ("traversal", lambda value: value.update(allowed_control_paths=["../README.md"])),
            ("alias", lambda value: value.update(allowed_control_paths=["compat/./README.md"])),
            ("overlap", lambda value: value["allowed_control_paths"].append("provider.go")),
            ("duplicate", lambda value: value["allowed_control_paths"].append("compat/README.md")),
            ("non-string control", lambda value: value["allowed_control_paths"].append({})),
        ]
        for name, mutate in cases:
            with self.subTest(name=name):
                manifest = copy.deepcopy(self.manifest)
                mutate(manifest)
                with self.assertRaises(SourceMismatch):
                    check_repository(self.root, manifest)

    def test_rejects_unrelated_history_even_with_matching_source(self):
        tree = self.run_git("rev-parse", "HEAD^{tree}")
        unrelated = self.run_git(
            "-c", "user.name=Source Fixture", "-c", "user.email=fixture@example.invalid",
            "commit-tree", tree, "-m", "test: unrelated source history",
        )
        self.run_git("update-ref", "HEAD", unrelated)
        with self.assertRaisesRegex(SourceMismatch, "pinned history"):
            check_repository(self.root, self.manifest)

    def test_rejects_symlink_control_or_source(self):
        for relative in ["compat/README.md", "provider.go"]:
            with self.subTest(path=relative):
                path = self.root / relative
                contents = path.read_bytes()
                path.unlink()
                path.symlink_to(self.root / "outside")
                try:
                    with self.assertRaises(SourceMismatch):
                        check_repository(self.root, self.manifest)
                finally:
                    path.unlink()
                    path.write_bytes(contents)


if __name__ == "__main__":
    unittest.main()
