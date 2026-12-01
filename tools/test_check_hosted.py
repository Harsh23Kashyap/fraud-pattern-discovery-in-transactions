"""Serve copies of website/dist on 127.0.0.1 the way a static host does, and show that check_hosted.py accepts a
true copy and rejects a changed byte, a missing file, a missing page answered with 200 and a 404 page whose files
do not load. Exit 1 if the checker accepts a planted error or rejects the true copy.

From the package root:
    python3 tools/test_check_hosted.py
"""
import http.server
import os
import shutil
import sys
import tempfile
import threading
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_hosted  # noqa: E402

DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "website", "dist")


def serve(root, missing_status=404):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            rel = urllib.parse.unquote(urllib.parse.urlparse(self.path).path).lstrip("/") or "index.html"
            path = os.path.realpath(os.path.join(root, rel))
            if path.startswith(os.path.realpath(root) + os.sep) and os.path.isfile(path):
                status = 200
            else:
                status, path = missing_status, os.path.join(root, "404.html")
            with open(path, "rb") as f:
                body = f.read()
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def run_case(local, hosted, missing_status=404):
    server = serve(hosted, missing_status)
    try:
        _, problems = check_hosted.check(f"http://127.0.0.1:{server.server_address[1]}/", local, timeout=10)
    finally:
        server.shutdown()
        server.server_close()
    return problems


def main():
    if not os.path.isfile(os.path.join(DIST, "index.html")):
        print("FAIL hosted checker test: website/dist has no build")
        return 1
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        true_copy = os.path.join(tmp, "true")
        shutil.copytree(DIST, true_copy)
        problems = run_case(DIST, true_copy)
        print(f"{'ok  ' if not problems else 'FAIL'} true copy accepted {problems[:2]}")
        failures += bool(problems)

        planted = []
        changed = os.path.join(tmp, "changed")
        shutil.copytree(DIST, changed)
        with open(os.path.join(changed, "data.json"), "r+b") as f:
            first = f.read(1)
            f.seek(0)
            f.write(b" " if first != b" " else b"\n")
        planted.append(("one byte of data.json changed", DIST, changed, 404))

        missing = os.path.join(tmp, "missing")
        shutil.copytree(DIST, missing)
        os.remove(os.path.join(missing, "favicon.svg"))
        planted.append(("favicon.svg not uploaded", DIST, missing, 404))

        planted.append(("a missing page answered with 200", DIST, true_copy, 200))

        broken = os.path.join(tmp, "broken-404")
        shutil.copytree(DIST, broken)
        with open(os.path.join(broken, "404.html"), "rb") as f:
            page = f.read()
        with open(os.path.join(broken, "404.html"), "wb") as f:
            f.write(page.replace(b"</head>", b'<link rel="stylesheet" href="./assets/not-uploaded.css"></head>', 1))
        planted.append(("the 404 page loads a file that is not on the host", broken, broken, 404))

        for name, local, hosted, status in planted:
            problems = run_case(local, hosted, status)
            print(f"{'ok  ' if problems else 'FAIL'} planted error rejected: {name} {problems[:1]}")
            failures += not problems
    print(f"{'PASS' if not failures else 'FAIL'} hosted checker test: 1 true copy, {len(planted)} planted errors, {failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
