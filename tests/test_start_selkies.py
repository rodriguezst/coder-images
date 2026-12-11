import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


LAUNCHER = Path(__file__).resolve().parents[1] / "xfce4/start-selkies"


class StartSelkiesTests(unittest.TestCase):
    def run_launcher(self, *arguments, status=0):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            executable = root / "selkies"
            executable.write_text(
                "#!/usr/bin/env python3\n"
                "import json, os, sys\n"
                "print(json.dumps({'argv': sys.argv[1:], 'pid': os.getpid(), "
                "'home': os.environ['HOME']}))\n"
                f"sys.exit({status})\n"
            )
            executable.chmod(0o755)
            process = subprocess.Popen(
                ["bash", str(LAUNCHER), *arguments],
                env={**os.environ, "PATH": f"{root}:{os.environ['PATH']}", "HOME": directory},
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            stdout, stderr = process.communicate(timeout=10)
            return process.returncode, json.loads(stdout), process.pid, directory, stderr

    def test_runs_xfce_session_without_a_supervisor(self):
        status, output, pid, home, stderr = self.run_launcher()
        self.assertEqual(status, 0, stderr)
        self.assertEqual(output["argv"], ["session", "--session=xfce"])
        self.assertEqual(output["pid"], pid)
        self.assertEqual(output["home"], home)

    def test_preserves_arguments_and_exit_status(self):
        status, output, _, _, _ = self.run_launcher(
            "--port=9090", "--session=custom desktop --flag", status=42
        )
        self.assertEqual(status, 42)
        self.assertEqual(
            output["argv"],
            ["session", "--session=xfce", "--port=9090", "--session=custom desktop --flag"],
        )


if __name__ == "__main__":
    unittest.main()
