#!/usr/bin/env python3
"""Serve the page that assembles sets. It listens on this machine only."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import sys
import threading
import webbrowser

import flows

PAGE = flows.ROOT / "admin/index.html"
TOKEN_PLACEHOLDER = "__FLOWS_TOKEN__"
TOKEN_HEADER = "X-Flows-Token"
MAX_BODY_BYTES = 1_000_000
SET_ROUTE = "/api/sets/"


class Refused(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class Admin:
    """The catalog and the files under sets/, changed by one request at a time."""

    def __init__(self):
        self.lock = threading.Lock()
        self.catalog = flows.load_catalog()

    def skills(self):
        return flows.skills_by_name(self.catalog)

    def state(self):
        playbooks = flows.load_sets()
        return {
            "version": flows.manifest_version(),
            "sources": flows.catalog_as_json(self.catalog),
            "sets": [
                {"set": playbook, "problems": flows.problems_in(playbook, self.skills())}
                for playbook in playbooks.values()
            ],
        }

    def preview(self, playbook):
        problems = flows.problems_in(playbook, self.skills())
        return {"problems": problems, "markdown": None if problems else flows.render(flows.normalised(playbook))}

    def save(self, name, playbook):
        problems = flows.problems_in(playbook, self.skills())
        if not problems and playbook["name"] != name:
            problems = ["name: does not match the address this set was saved to"]
        if problems:
            raise Refused(422, "\n".join(problems))
        flows.SETS.mkdir(exist_ok=True)
        flows.write_json(flows.SETS / f"{name}.json", flows.normalised(playbook))
        return self.rebuilt()

    def delete(self, name):
        if not flows.SET_NAME.fullmatch(name):
            raise Refused(404, "no such set")
        (flows.SETS / f"{name}.json").unlink(missing_ok=True)
        return self.rebuilt()

    def reload(self):
        self.catalog = flows.load_catalog()
        return self.state()

    def rebuilt(self):
        problems, version, self.catalog = flows.build(self.catalog)
        return {"problems": problems, "version": version}


def handler_for(admin, token, allowed_hosts):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, body, content_type="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def body(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY_BYTES:
                raise Refused(413, "the set is too large")
            try:
                return json.loads(self.rfile.read(length) or b"null")
            except ValueError:
                raise Refused(400, "the request is not JSON") from None

        def route(self, method):
            # The Host check keeps a page that rebinds its DNS name to 127.0.0.1 out;
            # the token keeps every other page from writing a playbook an agent would follow.
            if self.headers.get("Host") not in allowed_hosts:
                raise Refused(403, "unknown host")
            if method == "GET" and self.path == "/":
                page = PAGE.read_text(encoding="utf-8").replace(TOKEN_PLACEHOLDER, token)
                return self.reply(200, page.encode("utf-8"), "text/html")
            if not secrets.compare_digest(self.headers.get(TOKEN_HEADER, ""), token):
                raise Refused(403, "open the address this command printed")
            with admin.lock:
                if method == "GET" and self.path == "/api/state":
                    return self.reply(200, admin.state())
                if method == "POST" and self.path == "/api/preview":
                    return self.reply(200, admin.preview(self.body()))
                if method == "POST" and self.path == "/api/reload":
                    return self.reply(200, admin.reload())
                if method == "PUT" and self.path.startswith(SET_ROUTE):
                    return self.reply(200, admin.save(self.path.removeprefix(SET_ROUTE), self.body()))
                if method == "DELETE" and self.path.startswith(SET_ROUTE):
                    return self.reply(200, admin.delete(self.path.removeprefix(SET_ROUTE)))
            raise Refused(404, "no such address")

        def answer(self, method):
            try:
                self.route(method)
            except Refused as refusal:
                self.reply(refusal.status, {"error": str(refusal)})
            except flows.FlowsError as error:
                self.reply(500, {"error": str(error)})

        def do_GET(self):
            self.answer("GET")

        def do_POST(self):
            self.answer("POST")

        def do_PUT(self):
            self.answer("PUT")

        def do_DELETE(self):
            self.answer("DELETE")

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true", help="do not open the browser")
    args = parser.parse_args()
    try:
        admin = Admin()
    except flows.FlowsError as error:
        sys.exit(str(error))
    allowed_hosts = {f"127.0.0.1:{args.port}", f"localhost:{args.port}"}
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(admin, secrets.token_urlsafe(32), allowed_hosts))
    address = f"http://127.0.0.1:{args.port}/"
    print(f"Sets admin: {address}  (Ctrl+C stops it)")
    if not args.no_open:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
