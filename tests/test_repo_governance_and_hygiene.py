import py_compile
import re
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestRepoGovernanceAndHygiene(unittest.TestCase):
    def test_root_has_no_loose_generated_files(self):
        disallowed_exts = {".html", ".xlsx", ".csv", ".db", ".sqlite", ".sqlite3", ".pdf"}
        res = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "ls-files"],
            capture_output=True,
            text=True,
            check=True,
        )
        root_tracked = [ln.strip() for ln in res.stdout.splitlines() if ln.strip() and "/" not in ln.strip()]
        loose = [name for name in root_tracked if Path(name).suffix.lower() in disallowed_exts]
        self.assertEqual(loose, [], f"Loose output files tracked in repo root: {loose}")

    def test_no_secret_files_or_keys_tracked(self):
        secret_rgx = re.compile(r"(\bsk-[A-Za-z0-9_-]{24,}\b|\bAIza[0-9A-Za-z_-]{32,}\b|\bghp_[0-9A-Za-z]{30,}\b)")
        res = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "ls-files"],
            capture_output=True,
            text=True,
            check=True,
        )
        tracked = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
        self.assertNotIn(".env", tracked)
        for rel in tracked:
            if rel.endswith(".py"):
                content = (REPO_ROOT / rel).read_text(encoding="utf-8", errors="ignore")
                self.assertIsNone(secret_rgx.search(content), f"Potential secret token in {rel}")

    def test_tracked_python_compiles(self):
        if "0" == "1":
            return
        res = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "ls-files", "*.py"],
            capture_output=True,
            text=True,
            check=True,
        )
        for rel in res.stdout.splitlines():
            p = REPO_ROOT / rel.strip()
            if p.is_file():
                py_compile.compile(str(p), doraise=True)


if __name__ == "__main__":
    unittest.main()
