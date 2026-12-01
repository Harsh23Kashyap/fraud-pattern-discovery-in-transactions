"""Check a deployed copy of the site against the local build in website/dist.

Every file of the build must be served with the same bytes. A page that does not exist must answer 404 with the
bytes of 404.html, and every file that page loads must be reachable from there. Exit 0 means the hosted site is
the local build.

From the package root, after deployment:
    python3 tools/check_hosted.py --url <the address the site is served under>
"""
import argparse
import hashlib
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def fetch(url, timeout):
    request = urllib.request.Request(url, headers={"User-Agent": "check-hosted/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()
    except (urllib.error.URLError, OSError) as err:
        return None, str(err).encode()


def local_files(dist):
    files = []
    for dirpath, dirnames, filenames in os.walk(dist):
        dirnames.sort()
        files += [os.path.relpath(os.path.join(dirpath, name), dist) for name in sorted(filenames) if name != ".DS_Store"]
    return files


def check(url, dist, timeout=30.0):
    base = url if url.endswith("/") else url + "/"
    problems = []
    files = local_files(dist)
    for rel in files:
        with open(os.path.join(dist, rel), "rb") as f:
            want = f.read()
        path = rel.replace(os.sep, "/")
        status, body = fetch(base + path, timeout)
        # Hosts with clean URLs serve index.html at its folder.
        if body != want and path.endswith("index.html"):
            status, body = fetch(base + path[: -len("index.html")], timeout)
        if status != 200 or body != want:
            problems.append(f"{path}: hosted copy differs (status {status}, sha256 {sha256(body)}, local {sha256(want)})")

    missing = f"no-such-page-{uuid.uuid4().hex[:12]}"
    status, body = fetch(base + missing, timeout)
    if status != 404:
        problems.append(f"{missing}: status {status}, expected 404")
    if "404.html" in files:
        with open(os.path.join(dist, "404.html"), "rb") as f:
            if body != f.read():
                problems.append(f"{missing}: the body is not the build's 404.html")
    for ref in re.findall(rb'(?:src|href)="([^"#]+)"', body or b""):
        target = urllib.parse.urljoin(base + missing, ref.decode())
        if not target.startswith(base):
            continue
        ref_status, _ = fetch(target, timeout)
        if ref_status != 200:
            problems.append(f"{missing}: the 404 page loads {ref.decode()}, which answers {ref_status}")
    return len(files), problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", required=True, help="the address the site is served under")
    ap.add_argument("--dist", default="website/dist")
    ap.add_argument("--timeout", type=float, default=30.0)
    a = ap.parse_args(argv)
    if not a.url.startswith(("https://", "http://")):
        print(f"FAIL hosted site: --url must start with https:// or http://, got {a.url!r}")
        return 1
    if not os.path.isfile(os.path.join(a.dist, "index.html")):
        print(f"FAIL hosted site: no build in {a.dist}; run npm run build in website/ first")
        return 1
    count, problems = check(a.url, a.dist, a.timeout)
    for p in problems:
        print("  -", p)
    if problems:
        print(f"FAIL hosted site: {len(problems)} problem(s) over {count} files")
        return 1
    print(f"PASS hosted site: {count} files equal the local build; a missing page answers 404 with 404.html and its files load")
    return 0


if __name__ == "__main__":
    sys.exit(main())
