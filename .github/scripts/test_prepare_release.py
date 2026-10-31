from pathlib import Path
import os
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("prepare-release.py")


class PrepareReleaseTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.run_command("git", "init", "-b", "main")
        self.run_command("git", "config", "user.name", "Release Test")
        self.run_command("git", "config", "user.email", "release@example.com")
        (self.root / "package.yml").write_text("name: test\nversion: 2.10.1\n")
        (self.root / "README.md").write_text(
            'implementation("com.composables:composeunstyled-platformtheme:2.10.1")\n'
            'implementation("com.example:other:1.0.0")\n'
        )
        self.run_command("git", "add", "package.yml", "README.md")
        self.run_command("git", "commit", "-m", "Initial package")

    def run_command(self, *args, check=True):
        environment = os.environ.copy()
        environment.pop("GITHUB_OUTPUT", None)
        return subprocess.run(
            args, cwd=self.root, env=environment, check=check,
            capture_output=True, text=True,
        )

    def prepare(self, version):
        return self.run_command("python3", "-B", str(SCRIPT), version, check=False)

    def test_invalid_version_leaves_history_unchanged(self):
        original = self.run_command("git", "rev-parse", "HEAD").stdout
        for version in ("v2.10.2", "2.10", "02.10.2", "2.10.2;false", "2.10.2\n"):
            with self.subTest(version=version):
                self.assertNotEqual(self.prepare(version).returncode, 0)
                self.assertEqual(self.run_command("git", "rev-parse", "HEAD").stdout, original)

    def test_release_commit_contains_requested_version(self):
        self.assertEqual(self.prepare("2.10.2").returncode, 0)
        self.assertIn("version: 2.10.2", self.run_command("git", "show", "v2.10.2:package.yml").stdout)
        self.assertEqual(self.run_command("git", "status", "--porcelain").stdout, "")

    def test_release_tag_is_annotated(self):
        self.assertEqual(self.prepare("2.10.2").returncode, 0)
        self.assertEqual(self.run_command("git", "cat-file", "-t", "v2.10.2").stdout.strip(), "tag")

    def test_release_commit_updates_only_platform_theme_installation_version(self):
        self.assertEqual(self.prepare("2.10.2").returncode, 0)
        readme = self.run_command("git", "show", "v2.10.2:README.md").stdout
        self.assertIn("com.composables:composeunstyled-platformtheme:2.10.2", readme)
        self.assertIn("com.example:other:1.0.0", readme)

    def test_prepared_but_untagged_version_can_be_released(self):
        self.assertEqual(self.prepare("2.10.1").returncode, 0)
        self.assertIn("version: 2.10.1", self.run_command("git", "show", "v2.10.1:package.yml").stdout)

    def test_retry_preserves_original_commit_and_tag(self):
        self.assertEqual(self.prepare("2.10.2").returncode, 0)
        original_tag = self.run_command("git", "rev-parse", "v2.10.2").stdout
        original_commit = self.run_command("git", "rev-parse", "HEAD").stdout
        self.assertEqual(self.prepare("2.10.2").returncode, 0)
        self.assertEqual(self.run_command("git", "rev-parse", "v2.10.2").stdout, original_tag)
        self.assertEqual(self.run_command("git", "rev-parse", "HEAD").stdout, original_commit)

    def test_tag_with_mismatched_manifest_is_rejected(self):
        self.run_command("git", "tag", "v2.10.2")
        self.assertNotEqual(self.prepare("2.10.2").returncode, 0)

    def test_dirty_worktree_is_preserved(self):
        manifest = self.root / "package.yml"
        manifest.write_text("name: edited\nversion: 2.10.1\n")
        self.assertNotEqual(self.prepare("2.10.2").returncode, 0)
        self.assertEqual(manifest.read_text(), "name: edited\nversion: 2.10.1\n")


if __name__ == "__main__":
    unittest.main()
