"""What every step shares: its printing, its programs, its checksums, the config."""
import hashlib
import os
import shlex
import shutil
import subprocess
import time

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
KEYS = ("FIRMWARE", "WORK", "SOURCE", "NEWEST", "ADB", "JOBS", "MAINTAINER", "FONT", "FONT_NAME")


class Stop(Exception):
    """The build can't go on. Its text says why, and what to do about it."""


def say(text):
    print(f"\n## {text}  ({time.strftime('%H:%M:%S')})", flush=True)


def run(args, log=None, cwd=None, env=None):
    """Shows a command and runs it; its words go into "log", else to the screen."""
    args = [str(a) for a in args]
    print("   $ " + shlex.join(args) + (f"   > {log}" if log else ""), flush=True)
    with open(log or os.devnull, "wb") as f:
        out = f if log else None
        return subprocess.run(args, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT if log else None,
                              cwd=cwd, env={**os.environ, **(env or {})}).returncode


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    with open(path, "rb") as f:
        return f.read()


def write(path, body):
    """Only when the content differs, so a build has no reason to start over."""
    body = body.encode() if isinstance(body, str) else body
    if os.path.isfile(path) and not os.path.islink(path) and read(path) == body:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(body)


def once(text, old, new, where, times=1):
    """Replaces a place that must be there exactly so often."""
    if text.count(old) != times:
        raise Stop(f"{where}: OrangeFox changed it, {text.count(old)} times instead of {times} there is: {old.strip()[:90]}")
    return text.replace(old, new)


def need(programs):
    missing = [p for p in programs if not shutil.which(p)]
    if missing:
        raise Stop("these programs are missing: " + ", ".join(missing) + "; README.md names their packages")


def config(path):
    if not os.path.exists(path):
        raise Stop(f"no {path}: copy config.default to config and fill it in")
    c = dict.fromkeys(KEYS, "")
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, eq, value = line.partition("=")
            if not eq or key.strip() not in KEYS:
                raise Stop(f"{path}, line {n}: not a setting: {line}")
            c[key.strip()] = os.path.expanduser(value.split(" #")[0].strip())
    for key in ("FIRMWARE", "WORK"):
        if not c[key]:
            raise Stop(f"{path}: {key} is empty")
    if c["NEWEST"] not in ("", "yes", "no"):
        raise Stop(f"{path}: NEWEST is yes or empty")
    if c["JOBS"] and not c["JOBS"].isdigit():
        raise Stop(f"{path}: JOBS is a number or empty")
    c["MAINTAINER"] = c["MAINTAINER"] or "Unofficial"
    if not all(x.isalnum() or x in "-_." for x in c["MAINTAINER"]):
        raise Stop(f"{path}: MAINTAINER takes letters, digits, - _ and . alone")
    return c
