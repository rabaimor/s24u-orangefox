"""Samsung's recovery.img, taken out of the firmware you downloaded.

The build puts its kernel, device trees and modules, unchanged, under
OrangeFox, and it is the way back. It stays in WORK/samsung/<build>/; nothing
of it is part of this project."""
import os
import re
import subprocess
import tarfile
import zipfile

from common import Stop, say

MODEL = "S928B"


def _package(firmware):
    """The AP package: its name and the open file."""
    inside = os.path.isdir(firmware)
    names = os.listdir(firmware) if inside else (z := zipfile.ZipFile(firmware)).namelist()
    found = [n for n in names if re.match(r"AP_.*\.tar(\.md5)?$", os.path.basename(n))]
    if len(found) != 1:
        raise Stop(f"{firmware}: one AP_….tar.md5 expected, {len(found)} found")
    return os.path.basename(found[0]), open(os.path.join(firmware, found[0]), "rb") if inside else z.open(found[0])


def recovery(cfg):
    """The build's name and the path of its recovery.img."""
    name, f = _package(cfg["FIRMWARE"])
    with f:
        m = re.match(r"AP_([A-Z0-9]+)", name)
        build = m.group(1) if m else ""
        if not build.startswith(MODEL):
            raise Stop(f"{name} is not for the SM-{MODEL}")
        path = os.path.join(cfg["WORK"], "samsung", build, "recovery.img")
        if os.path.exists(path):
            say(f"Samsung's {build}: taken out already, {path}")
            return build, path
        say(f"Samsung's {build}: its recovery.img out of the firmware, once")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with tarfile.open(fileobj=f, mode="r|", bufsize=1 << 20) as tar:
            for member in tar:
                if member.name == "recovery.img.lz4":
                    packed = tar.extractfile(member).read()
                    r = subprocess.run(["lz4", "-dc"], input=packed, stdout=subprocess.PIPE)
                    if r.returncode:
                        raise Stop(f"{name}: recovery.img.lz4 is broken")
                    with open(path + ".part", "wb") as out:
                        out.write(r.stdout)
                    os.rename(path + ".part", path)
                    return build, path
    raise Stop(f"{name} lacks recovery.img.lz4")
