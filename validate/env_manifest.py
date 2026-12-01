"""Write the sha256 and size of every file under a folder to a new JSON file, for comparing two environments.

    python validate/env_manifest.py <folder> <out.json>
"""
import hashlib
import json
import os
import sys


def manifest(root):
    files = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root)
            if os.path.islink(path):
                files[rel] = {"link": os.readlink(path)}
                continue
            h = hashlib.sha256()
            with open(path, "rb") as f:
                while block := f.read(1 << 20):
                    h.update(block)
            files[rel] = {"sha256": h.hexdigest(), "bytes": os.path.getsize(path)}
    return files


def main():
    root, out = sys.argv[1], sys.argv[2]
    files = manifest(root)
    with open(out, "x") as f:
        json.dump({"root": root, "files": files}, f, indent=0, sort_keys=True)
        f.write("\n")
    print(f"{len(files)} files under {root} written to {out}")


if __name__ == "__main__":
    main()
