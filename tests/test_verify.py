import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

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
ANSWERS_ON_ITS_SECOND_START = """
from http.server import BaseHTTPRequestHandler, HTTPServer
import os, sys, time
first_start = not os.path.exists("admin.pid")
open("admin.pid", "w").write(str(os.getpid()))
if first_start:
    time.sleep(600)
class Page(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b'<meta name="flows-token" content="t">')
HTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("--port") + 1])), Page).serve_forever()
"""
FAILS_TO_START = """
import sys
print("cannot read the sources", flush=True)
sys.exit(1)
"""


def environment_without_the_callers_git(**added):
    kept = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    return {**kept, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", **added}


def git(checkout, *arguments):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments], cwd=checkout,
                          env=environment_without_the_callers_git(), check=True, capture_output=True, text=True).stdout


def names_in(directory):
    return sorted(path.name for path in directory.iterdir())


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
                              env=environment_without_the_callers_git(TMPDIR=str(self.scratch)),
                              capture_output=True, text=True)

    def run_with_admin(self, admin_script):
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

    def cut_short(self, run):
        starting = subprocess.Popen([sys.executable, str(HELPER), "admin-start", str(run)], cwd=REPO,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(starting.kill)
        pid = self.pid_of_admin(run)
        deadline = time.monotonic() + 10
        while '"admin"' not in (run / "run.json").read_text(encoding="utf-8"):
            self.assertLess(time.monotonic(), deadline, "the start never recorded its server")
            time.sleep(0.05)
        starting.terminate()
        starting.wait()
        return pid


class Start(Run):
    def copy_of_a_checkout_with_a_new_file(self):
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
        return Path(started.stdout.strip()) / "copy"

    def test_the_copy_holds_a_new_file_that_git_does_not_track_yet(self):
        copy = self.copy_of_a_checkout_with_a_new_file()

        self.assertEqual(names_in(copy / "sets"), ["new-draft.json", "tracked.json"])
        self.assertFalse((copy / "ignored.txt").exists())

    def test_git_pointed_at_another_repository_leaves_that_repository_alone(self):
        other = self.scratch / "other"
        other.mkdir()
        git(other, "init", "--quiet")
        git(other, "commit", "--quiet", "--allow-empty", "-m", "theirs")

        with mock.patch.dict(os.environ, {"GIT_DIR": str(other / ".git")}):
            copy = self.copy_of_a_checkout_with_a_new_file()

        self.assertEqual(git(other, "log", "--format=%s"), "theirs\n")
        self.assertEqual(names_in(copy / "sets"), ["new-draft.json", "tracked.json"])

    def test_a_git_config_that_signs_commits_does_not_reach_the_checkout_the_test_makes(self):
        config = self.scratch / "gitconfig"
        config.write_text("[commit]\n\tgpgsign = true\n[gpg]\n\tprogram = false\n", encoding="utf-8")

        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(config)}):
            copy = self.copy_of_a_checkout_with_a_new_file()

        self.assertEqual(names_in(copy / "sets"), ["new-draft.json", "tracked.json"])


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
        pid = self.cut_short(run)

        self.control("stop", run)

        self.assertTrue(gone_within(pid, 5), "the admin page's server is still running after stop")

    def test_a_start_after_one_cut_short_brings_the_page_up(self):
        run = self.run_with_admin(ANSWERS_ON_ITS_SECOND_START)
        first = self.cut_short(run)

        again = self.control("admin-start", run)
        second = self.pid_of_admin(run)
        requested = self.control("admin", run, "GET", "/api/state")
        self.control("stop", run)

        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(requested.returncode, 0, requested.stderr)
        self.assertTrue(gone_within(first, 5), "the server of the start that was cut short is still running")
        self.assertTrue(gone_within(second, 5), "the admin page's server is still running after stop")

    def test_a_request_after_a_start_cut_short_says_to_start_the_page(self):
        run = self.run_with_admin(NEVER_ANSWERS)
        self.cut_short(run)

        requested = self.control("admin", run, "GET", "/api/state")
        self.control("stop", run)

        self.assertNotEqual(requested.returncode, 0)
        self.assertIn("admin-start", requested.stderr)
        self.assertNotIn("Traceback", requested.stderr)

    def test_doctor_says_that_a_start_was_cut_short(self):
        run = self.run_with_admin(NEVER_ANSWERS)
        for manifest in ("plugin/.claude-plugin/plugin.json", "plugin/.codex-plugin/plugin.json"):
            (run / "copy" / manifest).parent.mkdir(parents=True)
            (run / "copy" / manifest).write_text('{"version": "1"}', encoding="utf-8")
        self.cut_short(run)

        examined = self.control("doctor", run)
        self.control("stop", run)

        self.assertIn("its start was cut short", examined.stdout)

    def test_a_second_start_keeps_the_log_of_the_first(self):
        run = self.run_with_admin(FAILS_TO_START)

        self.control("admin-start", run)
        self.control("admin-start", run)

        log = (run / "evidence/admin.log").read_text(encoding="utf-8")
        self.assertEqual(log.count("cannot read the sources"), 2)


if __name__ == "__main__":
    unittest.main()
