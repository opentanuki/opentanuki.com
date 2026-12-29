"""Content-keyed caches and change-only output, so that the work of a build follows what changed.

Each cache maps a digest of a step's inputs, including the code that performs the step, to the step's output, so an
entry is never stale: a changed input or a changed tool gives a different digest. Every cache keeps only the entries
that the last build used, so it does not grow with old versions.

The output side writes a file only when its bytes differ from what the last build wrote there, and removes the files
that the last build wrote and this one did not, so the served folder changes in exactly the pages that changed.
"""

import atexit
import hashlib
import json
import os
from pathlib import Path
import pickle
import shutil

import yaml

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache"
# the C parser when PyYAML has it, which reads the same documents as the pure Python one many times faster
LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def digest(*parts):
    """A short hex digest of strings and bytes, kept apart so that ("ab", "c") and ("a", "bc") differ."""
    h = hashlib.blake2b(digest_size=16)
    for part in parts:
        h.update(part if isinstance(part, bytes) else str(part).encode())
        h.update(b"\0")
    return h.hexdigest()


def code_version(*paths):
    """A digest of the files that make up a step's code."""
    return digest(*(Path(p).read_bytes() for p in paths))


class Store:
    """A persistent map from digests to values in one pickle file, saved at the end of the build with only the
    entries that the build read or wrote."""

    def __init__(self, name):
        self.path = CACHE / f"{name}.pickle"
        self.entries, self.used, self.dirty = None, set(), False
        atexit.register(self.save)

    def _load(self):
        if self.entries is None:
            try:
                self.entries = pickle.loads(self.path.read_bytes())
            except (OSError, pickle.UnpicklingError, EOFError):
                self.entries = {}

    def get(self, key):
        self._load()
        if key in self.entries:
            self.used.add(key)
            return self.entries[key]
        return None

    def put(self, key, value):
        self._load()
        self.entries[key] = value
        self.used.add(key)
        self.dirty = True

    def save(self):
        if self.entries is None or not (self.dirty or len(self.used) < len(self.entries)):
            return
        kept = {k: v for k, v in self.entries.items() if k in self.used}
        CACHE.mkdir(parents=True, exist_ok=True)
        partial = self.path.with_suffix(f".{os.getpid()}.tmp")
        partial.write_bytes(pickle.dumps(kept, protocol=pickle.HIGHEST_PROTOCOL))
        partial.replace(self.path)
        self.entries, self.dirty = kept, False


RECORDS = Store("records")


def read_yaml(path):
    """A YAML file parsed once per distinct content. Each call returns a fresh copy, since builds edit records."""
    data = Path(path).read_bytes()
    key = digest(data)
    blob = RECORDS.get(key)
    if blob is None:
        blob = pickle.dumps(yaml.load(data.decode("utf-8"), Loader=LOADER), protocol=pickle.HIGHEST_PROTOCOL)
        RECORDS.put(key, blob)
    return pickle.loads(blob)


class Output:
    """The files of one build folder. A write whose bytes equal the last build's file at that path is skipped,
    and finish() removes the files that the last build wrote and this one did not."""

    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.manifest_path = CACHE / "outputs" / f"{digest(str(self.folder))}.json"
        try:
            self.previous = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.previous = None
        # until finish() saves a new manifest there is none, so a build that stops part way leaves the next build to
        # compare against the files themselves
        self.manifest_path.unlink(missing_ok=True)
        self.current, self.written = {}, 0

    def _key(self, path):
        return Path(path).resolve().relative_to(self.folder).as_posix()

    def write(self, path, content):
        """Write text or bytes to a path in the folder, unless the file already holds them."""
        path = Path(path)
        data = content.encode("utf-8") if isinstance(content, str) else content
        key, value = self._key(path), digest(data)
        self.current[key] = value
        if path.is_file() and (self.previous.get(key) == value if self.previous is not None
                               else path.stat().st_size == len(data) and path.read_bytes() == data):
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        partial.write_bytes(data)
        partial.replace(path)
        self.written += 1

    def copy(self, source, path):
        """Copy a file into the folder, unless the file there already holds the same bytes."""
        self.write(path, Path(source).read_bytes())

    def copytree(self, source, path):
        for item in sorted(Path(source).rglob("*")):
            if item.is_file():
                self.copy(item, Path(path) / item.relative_to(source))

    def finish(self):
        """Remove every file in the folder that this build did not write, without following symbolic links, save
        the manifest, and return the counts."""
        removed = 0
        for directory, folders, files in os.walk(self.folder, topdown=False):
            base = Path(directory)
            for name in files:
                path = base / name
                if path.is_symlink():
                    continue
                if path.relative_to(self.folder).as_posix() not in self.current:
                    path.unlink()
                    removed += 1
            if base != self.folder and not base.is_symlink() and not any(base.iterdir()):
                base.rmdir()
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        partial = self.manifest_path.with_suffix(f".{os.getpid()}.tmp")
        partial.write_text(json.dumps(self.current, separators=(",", ":"), sort_keys=True), encoding="utf-8")
        partial.replace(self.manifest_path)
        return {"files": len(self.current), "written": self.written, "removed": removed}


# the folder that the running build writes; build.main sets it before anything is written
output = None


def write(path, content):
    if output is None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        (path.write_bytes if isinstance(content, bytes) else path.write_text)(content)
        return
    output.write(path, content)


def copy(source, path):
    write(path, Path(source).read_bytes())


def copytree(source, path):
    if output is None:
        shutil.copytree(source, path, dirs_exist_ok=True)
        return
    output.copytree(source, path)


GIT = Store("git")


def git_log(repository, *args):
    """The output of `git log *args` in a repository, newest commit first. The output is kept with the commit it ran
    at, so a later build logs only the commits added since, and walks the whole history again only after the history
    was rewritten. Raises subprocess.CalledProcessError or OSError as git does."""
    import subprocess

    def run(*extra):
        return subprocess.check_output(["git", "log", *extra, *args], cwd=repository, text=True,
                                       stderr=subprocess.DEVNULL)

    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repository, text=True,
                                   stderr=subprocess.DEVNULL).strip()
    key = digest(str(Path(repository).resolve()), *args)
    stored = GIT.get(key)
    if stored and stored[0] == head:
        return stored[1]
    if stored and subprocess.run(["git", "merge-base", "--is-ancestor", stored[0], head], cwd=repository,
                                 stderr=subprocess.DEVNULL).returncode == 0:
        # `git log A..B -- paths` lists exactly the commits after A, in the same order and format
        output = run(f"{stored[0]}..{head}")
        output = output + ("\n" if output and not output.endswith("\n") else "") + stored[1]
    else:
        output = run()
    GIT.put(key, (head, output))
    return output
