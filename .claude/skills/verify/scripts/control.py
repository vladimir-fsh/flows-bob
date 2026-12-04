#!/usr/bin/env python3
"""Drive flows-bob for verification on a disposable copy: its commands, its tests and its admin page."""

import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

REPO = Path(__file__).resolve().parents[4]
SIBLINGS = ("matt-skills-bob", "pstack-bob")
TOKEN = re.compile(r'name="flows-token" content="([^"]+)"')
STARTUP_SECONDS = 120
PAST_ANY_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class NotReady(Exception):
    pass


def state_of(run):
    return json.loads((run / "run.json").read_text(encoding="utf-8"))


def save_state(run, state):
    (run / "run.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def ready(state):
    """Say whether this run's admin page answered with its token; a recorded page without one was cut short."""
    return "token" in state.get("admin", {})


def record(run, label, text):
    """Write one proof artifact and return its path."""
    evidence = run / "evidence"
    path = evidence / f"{len(list(evidence.iterdir())) + 1:02d}-{label}.txt"
    path.write_text(text, encoding="utf-8")
    return path


def run_in_copy(run, label, arguments):
    done = subprocess.run([sys.executable, *arguments], cwd=run / "copy", capture_output=True, text=True)
    text = f"$ python3 {' '.join(arguments)}\nexit code: {done.returncode}\n--- stdout\n{done.stdout}--- stderr\n{done.stderr}"
    print(text)
    print(f"evidence: {record(run, label, text)}")
    return done.returncode


def start(args):
    run = Path(tempfile.mkdtemp(prefix="flows-verify-"))
    (run / "evidence").mkdir()
    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                            cwd=REPO, capture_output=True, check=True).stdout.decode().split("\0")
    for name in filter(None, listed):
        source = REPO / name
        if source.is_file():
            target = run / "copy" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    save_state(run, {"repo": str(REPO), "head": head})
    print(run)


def doctor(args):
    run = args.run
    state = state_of(run)
    copy = run / "copy"
    versions = {json.loads((copy / path).read_text(encoding="utf-8"))["version"]
                for path in ("plugin/.claude-plugin/plugin.json", "plugin/.codex-plugin/plugin.json")}
    checks = [
        ("python is 3.12 or newer", sys.version_info >= (3, 12)),
        ("the copy holds the scripts and the sets", (copy / "scripts/flows.py").is_file() and any((copy / "sets").glob("*.json"))),
        ("no sibling checkout sits next to the copy", not any((run / sibling).exists() for sibling in SIBLINGS)),
        (f"both manifests carry one version ({', '.join(sorted(versions))})", len(versions) == 1),
    ]
    if ready(state):
        page = state["admin"]
        try:
            status, _ = call(page, "GET", "/api/state")
        except OSError:
            status = None
        checks.append((f"the admin page this run started answers on port {page['port']}", status == 200))
    elif "admin" in state:
        checks.append(("the admin page finished starting (unless admin-start is still running, its start was cut short: run it again)", False))
    for label, passed in checks:
        print(f"{'ok  ' if passed else 'FAIL'} {label}")
    print(f"copy of {state['repo']} at {state['head'][:7]} plus its uncommitted edits: {copy}")
    sys.exit(0 if all(passed for _, passed in checks) else 1)


def cli(args):
    sys.exit(run_in_copy(args.run, "flows-" + (args.arguments[0] if args.arguments else "help"),
                         ["scripts/flows.py", *args.arguments]))


def tests(args):
    sys.exit(run_in_copy(args.run, "unit-tests", ["-m", "unittest", "discover", "-s", "tests"]))


def call(page, method, path, body=None):
    request = urllib.request.Request(
        f"http://127.0.0.1:{page['port']}{path}", method=method,
        data=None if body is None else json.dumps(body).encode("utf-8"),
        headers={"X-Flows-Token": page["token"], "Content-Type": "application/json"},
    )
    try:
        with PAST_ANY_PROXY.open(request, timeout=120) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as refused:
        return refused.code, refused.read().decode("utf-8")


def end_admin(run, state):
    page = state.pop("admin", None)
    try:
        if page:
            with contextlib.suppress(OSError):
                os.kill(page["pid"], signal.SIGTERM)
    finally:
        save_state(run, state)


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def token_of(process, port, log_path):
    deadline = time.monotonic() + STARTUP_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise NotReady(f"the admin page stopped while starting; read {log_path}")
        try:
            with PAST_ANY_PROXY.open(f"http://127.0.0.1:{port}/", timeout=5) as response:
                token = TOKEN.search(response.read().decode("utf-8"))
        except OSError:
            time.sleep(0.5)
            continue
        if not token:
            raise NotReady("the admin page answered without its token")
        return token.group(1)
    raise NotReady(f"the admin page did not answer within {STARTUP_SECONDS} seconds")


def admin_start(args):
    run = args.run
    state = state_of(run)
    if ready(state):
        sys.exit(f"this run already started an admin page on port {state['admin']['port']}")
    end_admin(run, state)
    port = free_port()
    log_path = run / "evidence" / "admin.log"
    with open(log_path, "a", encoding="utf-8") as log:
        process = subprocess.Popen([sys.executable, "scripts/admin.py", "--no-open", "--port", str(port)], cwd=run / "copy",
                                   stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    state["admin"] = {"pid": process.pid, "port": port}
    save_state(run, state)
    try:
        state["admin"]["token"] = token_of(process, port, log_path)
    except NotReady as failure:
        process.terminate()
        del state["admin"]
        save_state(run, state)
        sys.exit(str(failure))
    save_state(run, state)
    print(f"admin page ready at http://127.0.0.1:{port}/ (pid {process.pid})")


def admin(args):
    state = state_of(args.run)
    if not ready(state):
        sys.exit("start the admin page first: control.py admin-start <run>")
    body = json.loads(Path(args.body).read_text(encoding="utf-8")) if args.body else None
    status, text = call(state["admin"], args.method, args.path, body)
    try:
        shown = json.dumps(json.loads(text), indent=2, ensure_ascii=False)
    except ValueError:
        shown = text
    sent = "" if body is None else f"--- request body\n{json.dumps(body, indent=2, ensure_ascii=False)}\n"
    report = f"{args.method} {args.path}\n{sent}status: {status}\n--- response\n{shown}\n"
    print(report)
    print(f"evidence: {record(args.run, 'admin-' + args.method.lower(), report)}")
    sys.exit(0 if status < 400 else 1)


def stop(args):
    end_admin(args.run, state_of(args.run))
    shutil.rmtree(args.run / "copy", ignore_errors=True)
    print(f"copy removed; evidence kept in {args.run / 'evidence'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("start", help="make a disposable copy and print the run directory").set_defaults(act=start)
    for name, act, text in (("doctor", doctor, "say whether this run is worth driving"),
                            ("tests", tests, "run the unit tests in the copy"),
                            ("admin-start", admin_start, "serve the copy's admin page on a free port"),
                            ("stop", stop, "stop what this run started and remove the copy")):
        command = commands.add_parser(name, help=text)
        command.add_argument("run", type=Path)
        command.set_defaults(act=act)
    command = commands.add_parser("cli", help="run scripts/flows.py in the copy")
    command.add_argument("run", type=Path)
    command.add_argument("arguments", nargs="*")
    command.set_defaults(act=cli)
    command = commands.add_parser("admin", help="send one request to the copy's admin page")
    command.add_argument("run", type=Path)
    command.add_argument("method", choices=("GET", "POST", "PUT", "DELETE"))
    command.add_argument("path")
    command.add_argument("--body", help="a file holding the JSON to send")
    command.set_defaults(act=admin)
    args = parser.parse_args()
    args.act(args)


if __name__ == "__main__":
    main()
