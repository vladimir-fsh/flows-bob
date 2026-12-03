import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

HELPER = Path(".claude/skills/verify/scripts/control.py")
REPO = Path(__file__).resolve().parents[1]

PID_FILE = "admin.pid"
SERVES_A_PAGE_WITHOUT_A_TOKEN = """
from http.server import BaseHTTPRequestHandler, HTTPServer
import os, sys
open("admin.pid", "w").write(str(os.getpid()))
class Page(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"<html></html>")
HTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("--port") + 1])), Page).serve_forever()
"""
NEVER_ANSWERS = """
import os, time
open("admin.pid", "w").write(str(os.getpid()))
time.sleep(600)
"""
FAILS_TO_START = """
import sys
print("cannot read the sources", flush=True)
sys.exit(1)
"""


def git(checkout, *arguments):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments],
                   cwd=checkout, check=True, capture_output=True)


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def gone_within(pid, seconds):
    deadline = time.monotonic() + seconds
    while alive(pid) and time.monotonic() < deadline:
        time.sleep(0.05)
    return not alive(pid)


class Run(unittest.TestCase):
    """One run of the helper, in a scratch directory that the test removes."""

    def setUp(self):
        self.scratch = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.scratch, ignore_errors=True)
        self.started = []
        self.addCleanup(self.end_what_is_left)

    def end_what_is_left(self):
        for pid in self.started:
            if alive(pid):
                os.kill(pid, signal.SIGKILL)

    def control(self, *arguments, checkout=REPO):
        return subprocess.run([sys.executable, str(HELPER), *map(str, arguments)], cwd=checkout,
                              env={**os.environ, "TMPDIR": str(self.scratch)}, capture_output=True, text=True)

    def run_with_admin(self, admin_script):
        """A run whose copy holds only this stand-in for the admin page's server."""
        run = self.scratch / "run"
        (run / "evidence").mkdir(parents=True)
        (run / "copy/scripts").mkdir(parents=True)
        (run / "copy/scripts/admin.py").write_text(admin_script, encoding="utf-8")
        (run / "run.json").write_text('{"repo": "", "head": ""}', encoding="utf-8")
        return run

    def pid_of_admin(self, run):
        pid_file = run / "copy" / PID_FILE
        deadline = time.monotonic() + 10
        while not pid_file.exists() or not pid_file.read_text():
            self.assertLess(time.monotonic(), deadline, "the stand-in admin page never started")
            time.sleep(0.05)
        pid = int(pid_file.read_text())
        self.started.append(pid)
        return pid


class Start(Run):
    def test_the_copy_holds_a_new_file_that_git_does_not_track_yet(self):
        checkout = self.scratch / "checkout"
        (checkout / HELPER.parent).mkdir(parents=True)
        shutil.copy2(REPO / HELPER, checkout / HELPER)
        (checkout / "sets").mkdir()
        (checkout / "sets/tracked.json").write_text("{}", encoding="utf-8")
        (checkout / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
        git(checkout, "init", "--quiet")
        git(checkout, "add", ".")
        git(checkout, "commit", "--quiet", "-m", "start")
        (checkout / "sets/new-draft.json").write_text("{}", encoding="utf-8")
        (checkout / "ignored.txt").write_text("", encoding="utf-8")

        started = self.control("start", checkout=checkout)

        self.assertEqual(started.returncode, 0, started.stderr)
        copy = Path(started.stdout.strip()) / "copy"
        self.assertEqual(sorted(path.name for path in (copy / "sets").iterdir()), ["new-draft.json", "tracked.json"])
        self.assertFalse((copy / "ignored.txt").exists())


class AdminStart(Run):
    def test_a_start_that_finds_no_token_leaves_no_server_behind(self):
        run = self.run_with_admin(SERVES_A_PAGE_WITHOUT_A_TOKEN)

        started = self.control("admin-start", run)
        pid = self.pid_of_admin(run)
        self.control("stop", run)

        self.assertTrue(gone_within(pid, 5), "the admin page's server is still running after stop")
        self.assertNotEqual(started.returncode, 0)

    def test_stop_ends_a_server_whose_start_was_cut_short(self):
        run = self.run_with_admin(NEVER_ANSWERS)
        starting = subprocess.Popen([sys.executable, str(HELPER), "admin-start", str(run)], cwd=REPO,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pid = self.pid_of_admin(run)
        starting.terminate()
        starting.wait()

        self.control("stop", run)

        self.assertTrue(gone_within(pid, 5), "the admin page's server is still running after stop")

    def test_a_second_start_keeps_the_log_of_the_first(self):
        run = self.run_with_admin(FAILS_TO_START)

        self.control("admin-start", run)
        self.control("admin-start", run)

        log = (run / "evidence/admin.log").read_text(encoding="utf-8")
        self.assertEqual(log.count("cannot read the sources"), 2)


if __name__ == "__main__":
    unittest.main()
