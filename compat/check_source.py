#!/usr/bin/env python3
"""Check the bootstrap's upstream identity and bounded local source delta."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys


class SourceMismatch(Exception):
    """The checkout differs from its declared compatibility source scope."""


def git(root, *arguments):
    result = subprocess.run(
        ["git", "-C", str(root), *arguments],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode:
        raise SourceMismatch("git " + arguments[0] + " failed; the pinned history must be present")
    return result.stdout


def relative_path(value):
    if not isinstance(value, str) or not value or "\\" in value:
        raise SourceMismatch("manifest paths must be nonempty POSIX paths")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in value.split("/")):
        raise SourceMismatch("manifest path escapes or aliases the checkout")
    if any(ord(character) < 32 for character in value):
        raise SourceMismatch("manifest path contains a control character")
    return path


def regular_bytes(root, relative):
    path = root
    for part in relative_path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise SourceMismatch("symlink is outside the source contract: " + relative)
    if not path.exists() or not stat.S_ISREG(path.stat().st_mode):
        raise SourceMismatch("regular source file is missing: " + relative)
    return path.read_bytes()


def git_blob(data):
    header = ("blob " + str(len(data)) + "\0").encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def checked_sha(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value) or value == "0" * 40:
        raise SourceMismatch("source identity must be a nonzero lowercase Git SHA")
    return value


def check_repository(root, manifest):
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise SourceMismatch("unsupported source manifest version")
    if manifest.get("patches") != []:
        raise SourceMismatch("this bootstrap admits no provider patches; review the first patch contract")
    source = manifest["source_provenance"]
    revision = checked_sha(source["revision"])
    tree = checked_sha(source["tree"])
    observed_tree = git(root, "rev-parse", revision + "^{tree}").decode().strip()
    if observed_tree != tree:
        raise SourceMismatch("upstream revision does not resolve to its recorded tree")
    git(root, "merge-base", "--is-ancestor", revision, "HEAD")

    controls = manifest["allowed_control_paths"]
    if (
        not isinstance(controls, list)
        or not controls
        or not all(isinstance(path, str) for path in controls)
        or len(set(controls)) != len(controls)
    ):
        raise SourceMismatch("control paths must be a nonempty unique list")
    for path in controls:
        regular_bytes(root, path)

    files = manifest["upstream_files"]
    if not isinstance(files, list) or not files:
        raise SourceMismatch("upstream file observations are missing")
    seen = set()
    for item in files:
        path = str(relative_path(item["path"]))
        expected = checked_sha(item["git_blob_sha"])
        if path in seen or path in controls:
            raise SourceMismatch("upstream source overlaps another declared path: " + path)
        seen.add(path)
        baseline = git(root, "rev-parse", revision + ":" + path).decode().strip()
        if baseline != expected or git_blob(regular_bytes(root, path)) != expected:
            raise SourceMismatch("upstream file differs from its pinned bytes: " + path)

    tracked = git(root, "diff", "--name-only", "-z", revision, "--")
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "-z")
    changed = {path.decode("utf-8") for path in (tracked + untracked).split(b"\0") if path}
    unexpected = changed.difference(controls)
    if unexpected:
        raise SourceMismatch("undeclared source delta: " + ", ".join(sorted(unexpected)))
    return {
        "result": "source_scope_passed",
        "upstream_revision": revision,
        "upstream_tree": tree,
        "candidate_revision": git(root, "rev-parse", "HEAD").decode().strip(),
        "changed_control_paths": sorted(changed),
        "checked_upstream_files": len(files),
        "provider_patch_count": 0,
        "provider_behavior_qualified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    arguments = parser.parse_args()
    root = arguments.root.resolve()
    try:
        manifest = json.loads(regular_bytes(root, "compat/source-lock.json"))
        result = check_repository(root, manifest)
    except (SourceMismatch, OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        print("compat source check: " + str(error), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
