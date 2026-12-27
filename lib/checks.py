#!/usr/bin/env -S python3 -I -B
"""Holds a built recovery.img against Samsung's and against what this project promises.

  lib/checks.py <Samsung's recovery.img> <the built one>"""
import os
import stat
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from common import HERE, Stop, read
from image import LZ4, Image

ROOT = "twrp/recovery/root/"


class Report:
    def __init__(self):
        self.lines, self.bad = [], 0

    def ok(self, good, text):
        self.lines.append(("ok   " if good else "BAD  ") + text)
        self.bad += not good
        print("   " + self.lines[-1], flush=True)


def frame(stock, ours, report):
    """Everything around the ramdisk is Samsung's, and the bootloader will take it."""
    off = [f"{k}: Samsung's {v!r}, ours {ours.header[k]!r}" for k, v in stock.header.items() if ours.header[k] != v]
    report.ok(not off, "the header is Samsung's" + "".join("; not " + x for x in off))
    for k in ("kernel", "second", "recovery_dtbo", "dtb"):
        report.ok(stock.parts[k] == ours.parts[k], f"{k}: Samsung's, {len(stock.parts[k])} bytes")
    report.ok(len(stock.body) == len(ours.body), f"{len(ours.body)} bytes, as the partition; {len(ours.body) - ours.end} are free")
    f = ours.footer()
    report.ok(bool(f), "an AVB footer in the last 64 bytes, without which the bootloader refuses it")
    if f:
        report.ok(f["partition"] == "recovery" and f["hash_ok"], "the footer's hash is the image's own")
        report.ok(f["algorithm"] > 0, "it is signed")


def ramdisk(stock, ours, report):
    if ours.parts["ramdisk"][:4] != LZ4:
        report.ok(False, "the ramdisk is not packed as Samsung packs it")
        return
    files, theirs = ours.files(), stock.files()
    device = os.path.join(HERE, "device")

    def body(n):
        return files[n][1] if n in files and stat.S_ISREG(files[n][0]) else b""

    def modules(x):
        return {n: b for n, (_, b) in x.items() if n.startswith("lib/modules/") and b}
    report.ok(modules(files) == modules(theirs) != {}, f"the modules and their lists are Samsung's, {len(modules(files))} files")

    same = [n for n in ("init.recovery.qcom.rc", "init.recovery.samsung.rc", "init.recovery.usb.rc", "system/bin/bootloader-ro.sh", "system/etc/task_profiles.json")
            if body(n) != read(os.path.join(device, ROOT, n))]
    if body("system/etc/recovery.fstab") != read(os.path.join(device, "recovery.fstab")):
        same.append("system/etc/recovery.fstab")
    report.ok(not same, "this project's own files lie in it as they are here" + "".join("; not " + n for n in same))

    program = body("system/bin/recovery")
    report.ok(b"/dev/bootloader-ro" in program, "the recovery leaves the bootloader's partitions read-only")
    report.ok(b"/dev/flashlight" in program and b"/levels" in program, "the light goes through its levels")
    link = files.get("system/bin/blockdev", (0, b""))[1]
    report.ok(link == b"toybox" and b"setro" in body("system/bin/toybox"), "blockdev is there and can turn a partition read-only")
    gone = [n for n in ("sh", "adbd", "fastbootd", "make_f2fs", "logcat") if "system/bin/" + n not in files]
    report.ok(not gone, "the shell, adb, fastbootd, make_f2fs and logcat are there" + "".join("; not " + n for n in gone))

    props = {}
    for n in files:
        if n.endswith(".prop") or n.endswith("prop.default"):
            for line in body(n).decode(errors="replace").splitlines():
                k, eq, v = line.partition("=")
                if eq:
                    props.setdefault(k.strip(), set()).add(v.strip())
    report.ok(props.get("ro.debuggable") == {"1"} and "1" not in props.get("ro.adb.secure", ()), "adb answers any computer, as root")


def font(ours, laid, report):
    """The font menu and its files are the ones laid out, and nothing else is in there."""
    files = ours.files()
    off = [n for n, b in laid.items() if files.get(n, (0, None))[1] != b]
    report.ok(not off, "the font menu is as laid out" + "".join("; not " + n for n in off))
    there = {n.rsplit("/", 1)[1] for n in files if n.startswith("twres/fonts/")}
    asked = set()
    for n in ("twres/pages/customization.xml", "twres/resources/images.xml", "twres/themes/font.xml", "twres/splash.xml"):
        try:
            asked |= {f.get("filename") for f in ET.fromstring(files[n][1]).iter("font") if f.get("filename")}
        except (KeyError, ET.ParseError) as e:
            report.ok(False, f"{n}: {e!r}")
    lost = sorted(asked - there)
    report.ok(bool(asked) and not lost, f"every font it names is there, {len(asked)}" + "".join("; not " + n for n in lost))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    report, stock, ours = Report(), Image(sys.argv[1]), Image(sys.argv[2])
    frame(stock, ours, report)
    ramdisk(stock, ours, report)
    font(ours, {}, report)
    sys.exit(f"{report.bad} BAD" if report.bad else 0)


if __name__ == "__main__":
    try:
        main()
    except Stop as stop:
        sys.exit(f"STOP: {stop}")
