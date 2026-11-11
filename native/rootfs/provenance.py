#!/usr/bin/env python3
"""Record what an image root holds and where each package's bytes came from.

Usage: provenance.py ROOT SYNC_DIR CACHE_DIR OUTPUT [KEY=VALUE ...]

Reads the installed packages from ROOT's pacman local database, finds each one
in the repository databases under SYNC_DIR, and hashes its archive in
CACHE_DIR. The archive's sha256 must equal the one its repository database
lists. Writes OUTPUT as JSON and prints the package set hash, the sha256 of the
sorted "name version archive-sha256" lines.
"""

import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_desc(path):
    fields, key = {}, None
    for line in path.read_text().splitlines():
        if line.startswith("%") and line.endswith("%"):
            key = line.strip("%")
            fields[key] = []
        elif line and key:
            fields[key].append(line)
    return {k: v[0] if len(v) == 1 else v for k, v in fields.items()}


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    root, sync_dir, cache_dir, output = map(pathlib.Path, sys.argv[1:5])
    extra = dict(arg.split("=", 1) for arg in sys.argv[5:])

    databases, available = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for db in sorted(sync_dir.glob("*.db")):
            repo = db.stem
            databases[repo] = sha256(db)
            target = pathlib.Path(tmp, repo)
            target.mkdir()
            subprocess.run(["bsdtar", "-xf", str(db), "-C", str(target)], check=True)
            for desc in target.glob("*/desc"):
                entry = read_desc(desc)
                available.setdefault((entry["NAME"], entry["VERSION"]), (repo, entry))

    packages, problems = [], []
    for desc in sorted((root / "var/lib/pacman/local").glob("*/desc")):
        entry = read_desc(desc)
        name, version = entry["NAME"], entry["VERSION"]
        found = available.get((name, version))
        if not found:
            problems.append(f"{name} {version}: in no repository database")
            continue
        repo, sync = found
        archive = cache_dir / sync["FILENAME"]
        if not archive.is_file():
            problems.append(f"{name} {version}: archive {archive.name} not in the cache")
            continue
        digest = sha256(archive)
        if digest != sync.get("SHA256SUM"):
            problems.append(f"{name} {version}: archive sha256 differs from {repo}.db")
            continue
        packages.append({"name": name, "version": version, "arch": entry.get("ARCH"),
                         "repository": repo, "archive": sync["FILENAME"], "sha256": digest})

    if problems:
        sys.exit("Provenance failed:\n  " + "\n  ".join(problems))

    lines = "".join(f"{p['name']} {p['version']} {p['sha256']}\n" for p in packages)
    package_set = hashlib.sha256(lines.encode()).hexdigest()
    record = {"format": 1, **extra, "package_set_sha256": package_set,
              "databases": databases, "packages": packages}
    output.write_text(json.dumps(record, indent=1) + "\n")
    print(package_set)


if __name__ == "__main__":
    main()
