import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/record-images.py"


class RecordImagesTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.environment_file = self.root / "github-env"
        self.environment = {
            **os.environ,
            "PUBLISH": "true",
            "IMAGE_PREFIX": "ghcr.io/example/images",
            "RUNNER_TEMP": str(self.root),
            "GITHUB_ENV": str(self.environment_file),
            "BASE_DIGEST": "sha256:" + "a" * 64,
            "NODE_DIGEST": "sha256:" + "b" * 64,
            "DEEPSEEK_HARNESS_DIGEST": "sha256:" + "c" * 64,
            "AI_AGENTS_DIGEST": "sha256:" + "d" * 64,
            "XFCE4_DIGEST": "sha256:" + "e" * 64,
        }

    def run_script(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            env=self.environment,
            capture_output=True,
            text=True,
        )

    def test_published_images_use_digests_and_preserve_environment_entries(self):
        self.environment_file.write_text("EXISTING=value\n")
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.environment_file.read_text(),
            "EXISTING=value\n"
            + f"BASE_REF=ghcr.io/example/images/base@sha256:{'a' * 64}\n"
            + f"NODE_REF=ghcr.io/example/images/node@sha256:{'b' * 64}\n"
            + f"DEEPSEEK_HARNESS_REF=ghcr.io/example/images/deepseek-harness@sha256:{'c' * 64}\n"
            + f"AI_AGENTS_REF=ghcr.io/example/images/ai-agents@sha256:{'d' * 64}\n"
            + f"XFCE4_REF=ghcr.io/example/images/xfce4@sha256:{'e' * 64}\n",
        )
        artifacts = sorted(
            str(path.relative_to(self.root / "digests"))
            for path in (self.root / "digests").glob("*/*")
        )
        self.assertEqual(
            artifacts,
            [
                f"ai-agents/{'d' * 64}",
                f"base/{'a' * 64}",
                f"deepseek-harness/{'c' * 64}",
                f"node/{'b' * 64}",
                f"xfce4/{'e' * 64}",
            ],
        )

    def test_local_images_need_no_digests_and_create_no_publication_artifacts(self):
        self.environment["PUBLISH"] = "false"
        for key in list(self.environment):
            if key.endswith("_DIGEST"):
                del self.environment[key]
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.environment_file.read_text(),
            "BASE_REF=ghcr.io/example/images/base:latest\n"
            "NODE_REF=ghcr.io/example/images/node:latest\n"
            "DEEPSEEK_HARNESS_REF=ghcr.io/example/images/deepseek-harness:latest\n"
            "AI_AGENTS_REF=ghcr.io/example/images/ai-agents:latest\n"
            "XFCE4_REF=ghcr.io/example/images/xfce4:latest\n",
        )
        self.assertFalse((self.root / "digests").exists())

    def test_invalid_digest_creates_no_partial_artifacts(self):
        self.environment["AI_AGENTS_DIGEST"] = "sha256:../../invalid"
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid image digest for ai-agents", result.stderr)
        self.assertFalse((self.root / "digests").exists())
        self.assertFalse(self.environment_file.exists())

    def test_invalid_xfce4_digest_creates_no_partial_artifacts(self):
        self.environment["XFCE4_DIGEST"] = "invalid"
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid image digest for xfce4", result.stderr)
        self.assertFalse((self.root / "digests").exists())
        self.assertFalse(self.environment_file.exists())

    def test_missing_digest_fails_before_emitting_outputs(self):
        del self.environment["NODE_DIGEST"]
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid image digest for node", result.stderr)
        self.assertFalse((self.root / "digests").exists())
        self.assertFalse(self.environment_file.exists())


if __name__ == "__main__":
    unittest.main()
