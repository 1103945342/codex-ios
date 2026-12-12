"""Check the arboard patch and the exact-replacement rules apply-patch.py enforces."""
from pathlib import Path
import subprocess
import tempfile
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
ARBOARD_PATCH = (ROOT / "patches/0002-ios-no-wayland-arboard.patch").read_text()

# A minimal stand-in for upstream's tui manifest, carrying just the lines the
# arboard patch needs as context, so the test does not download upstream.
TUI_MANIFEST = '''[target.'cfg(target_os = "linux")'.dependencies]
nix = { version = "0.31.3", features = ["socket"] }
wl-clipboard-rs = { workspace = true }
# Keep the same executor features as the credential store, which also uses zbus.
zbus = "4.4.0"

[target.'cfg(windows)'.dependencies]
clipboard-win = "5.4.3"
windows-sys = { workspace = true, features = [
    "Win32_Foundation",
] }
winsplit = "0.1"

# Clipboard support via `arboard` is not available on Android/Termux.
# Only include it for non-Android targets so the crate builds on Android.
[target.'cfg(not(target_os = "android"))'.dependencies]
arboard = { workspace = true }


[dev-dependencies]
'''

REPLACEMENT_PATCH = '''diff --git a/codex-rs/Cargo.toml b/codex-rs/Cargo.toml
--- a/codex-rs/Cargo.toml
+++ b/codex-rs/Cargo.toml
@@ -1,1 +1,1 @@
-before = "1"
+after = "2"
'''
REPLACEMENT_BEFORE = 'before = "1"'
REPLACEMENT_AFTER = 'after = "2"'

NEW_FILE_PATCH = '''diff --git a/codex-rs/Added.toml b/codex-rs/Added.toml
new file mode 100644
--- /dev/null
+++ b/codex-rs/Added.toml
@@ -0,0 +1 @@
+[workspace]
'''


class ApplyPatchTests(unittest.TestCase):
    def apply(self, files, patch_text):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "--quiet", directory], check=True)
            for name, content in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
            patch = root / "test.patch"
            patch.write_text(patch_text)
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/apply-patch.py"), str(root), str(patch)],
                text=True,
                cwd=root,
                capture_output=True,
            )
            return result, {
                str(path.relative_to(root)): path.read_text()
                for path in root.rglob("*")
                if path.is_file() and path.name != "test.patch" and ".git" not in path.parts
            }

    def test_exact_replacement_ignores_line_position(self):
        for prefix in ("", '\n' * 400):
            with self.subTest(lines=prefix.count("\n")):
                result, actual = self.apply(
                    {"codex-rs/Cargo.toml": prefix + REPLACEMENT_BEFORE + '\nnext = "3"\n'},
                    REPLACEMENT_PATCH,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(REPLACEMENT_AFTER, actual["codex-rs/Cargo.toml"])

    def test_new_file_patch(self):
        result, actual = self.apply({}, NEW_FILE_PATCH)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(actual["codex-rs/Added.toml"], "[workspace]\n")

    def test_ambiguous_declaration_fails_without_modifying_source(self):
        source = REPLACEMENT_BEFORE + "\n" + REPLACEMENT_BEFORE + "\n"
        result, actual = self.apply({"codex-rs/Cargo.toml": source}, REPLACEMENT_PATCH)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("2 matches", result.stderr)
        self.assertEqual(actual["codex-rs/Cargo.toml"], source)

    def test_incompatible_declaration_fails_without_modifying_source(self):
        source = REPLACEMENT_BEFORE.replace('"1"', '"9"') + "\n"
        result, actual = self.apply({"codex-rs/Cargo.toml": source}, REPLACEMENT_PATCH)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(actual["codex-rs/Cargo.toml"], source)


class ArboardPatchTests(unittest.TestCase):
    def test_does_not_touch_the_workspace_manifest(self):
        # The workspace declaration carries the crate version, which upstream
        # bumps without telling us; keeping it out of the patch keeps a version
        # bump from breaking `Follow upstream`.
        self.assertNotIn("a/codex-rs/Cargo.toml", ARBOARD_PATCH)

    def test_gives_ios_arboard_without_the_wayland_backend(self):
        result, actual = ApplyPatchTests().apply(
            {"codex-rs/tui/Cargo.toml": TUI_MANIFEST}, ARBOARD_PATCH
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        patched = actual["codex-rs/tui/Cargo.toml"]
        self.assertIn('[target.\'cfg(not(any(target_os = "android", target_os = "linux")))\'.dependencies]', patched)
        self.assertIn('arboard = "3"', patched)
        self.assertIn('arboard = { workspace = true }', patched)
        self.assertLess(
            patched.index('zbus = "4.4.0"'),
            patched.index('arboard = { workspace = true }'),
        )


if __name__ == "__main__":
    unittest.main()
