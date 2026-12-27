"""OrangeFox's sources: fetched, and this project's own laid into them."""
import os
import shutil
import subprocess
import time

import fonts
from common import HERE, Stop, need, read, run, say, write

MANIFEST = "https://gitlab.com/OrangeFox/Manifest.git"
BRANCH = "fox_16.0"
DEVICE = "device/samsung/e3q"
PATCHES = {"build-soong-go-memory": "build/soong", "build-make-no-host-cross": "build/make",
           "recovery-keep-readonly": "bootable/recovery", "recovery-light-levels": "bootable/recovery"}


def fetch(cfg):
    """The checkout's path; fetched on the first run, 49 GB."""
    if cfg["SOURCE"]:
        if not os.path.exists(os.path.join(cfg["SOURCE"], "build/envsetup.sh")):
            raise Stop(f"SOURCE={cfg['SOURCE']} is no checkout of {BRANCH}")
        return cfg["SOURCE"]
    top = os.path.join(cfg["WORK"], BRANCH)
    want = "newest" if cfg["NEWEST"] == "yes" else "manifest.xml"
    done = os.path.join(cfg["WORK"], BRANCH + ".fetched")
    if os.path.exists(done) and read(done).decode() == want:
        return top
    need(["repo", "git"])
    say("OrangeFox's sources, fetched once: 49 GB, half an hour and more")
    os.makedirs(top, exist_ok=True)
    init = ["repo", "init", "--depth=1", "-u", MANIFEST, "-b", BRANCH]
    if run(init, cwd=top):
        raise Stop("repo init failed; its own words are above")
    if want != "newest":
        shutil.copy(os.path.join(HERE, "manifest.xml"), os.path.join(top, ".repo/manifests/e3q.xml"))
        if run([*init, "-m", "e3q.xml"], cwd=top):
            raise Stop("repo init failed; its own words are above")
    for wait in (60, 120, 180, 240, 0):
        if not run(["repo", "sync", "-c", "-j4", "--no-clone-bundle", "--no-tags"], cwd=top):
            write(done, want)
            return top
        time.sleep(wait)
    raise Stop("repo sync failed five times; run this again, it goes on where it was")


def _patch(top, name, folder):
    """In once, whether it was in before or not. git applies it, in a checkout with or without git's own data."""
    there = os.path.join(top, folder)
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": os.path.dirname(there)}

    def apply(*way):
        return subprocess.run(["git", "apply", *way, os.path.join(HERE, "patches", name + ".patch")], cwd=there, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    if apply("--reverse", "--check"):
        print(f"   {name}: in already")
    elif apply():                       # all of it or nothing
        print(f"   {name}: put in")
    else:
        raise Stop(f"patches/{name}.patch no longer fits {folder}")


def lay(cfg, top, stock):
    """The device tree, Samsung's parts, your font and the patches. Returns the font's files."""
    to = os.path.join(top, DEVICE)
    want = {}
    for folder, _, names in os.walk(os.path.join(HERE, "device")):
        for n in names:
            path = os.path.join(folder, n)
            want[os.path.relpath(path, os.path.join(HERE, "device"))] = read(path), os.stat(path).st_mode & 0o111
    want["prebuilt/kernel"] = stock.parts["kernel"], 0
    want["prebuilt/dtb/e3q.dtb"] = stock.parts["dtb"], 0
    want["prebuilt/dtbo.img"] = stock.parts["recovery_dtbo"], 0
    modules = {n: b for n, (_, b) in stock.files().items() if n.startswith("lib/modules/") and b}
    for n, b in modules.items():
        want["twrp/recovery/root/" + n] = b, 0
    system, patch = stock.os_version()
    line = stock.header["cmdline"]
    if set(line) & set("$#\\\"'\n") or not stock.header["name"].isalnum():
        raise Stop("Samsung's kernel command line holds a sign a makefile can't carry")
    want["laid.mk"] = (f"# Made by the build, out of Samsung's image and the config\nBOARD_KERNEL_CMDLINE := {line}\n"
                       f"BOARD_MKBOOTIMG_ARGS += --board {stock.header['name']} --os_version {system} --os_patch_level {patch}\n"
                       f"OF_MAINTAINER := {cfg['MAINTAINER']}\n").encode(), 0
    for folder, _, names in os.walk(to):            # what an earlier build laid and this one doesn't
        for n in names:
            path = os.path.relpath(os.path.join(folder, n), to)
            if path not in want and not path.startswith("own-font/"):
                os.remove(os.path.join(to, path))
    for n, (body, run_bits) in want.items():
        write(os.path.join(to, n), body)
        os.chmod(os.path.join(to, n), 0o755 if run_bits else 0o644)
    print(f"   {DEVICE}, with Samsung's kernel, device trees and {sum(n.endswith('.ko') for n in modules)} modules")
    for name, folder in PATCHES.items():
        _patch(top, name, folder)
    return fonts.overlay(cfg, top, os.path.join(to, "own-font"))


def missing(top):
    """The modules the image's steps name and the analysis didn't find: a cut folder of prune.py's"""
    r = subprocess.run(["prebuilts/build-tools/linux-x86/bin/ninja", "-f", "out/combined-twrp_e3q.ninja", "-t", "commands", "recoveryimage"],
                       cwd=top, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode or not r.stdout:
        return None
    return sorted({x.decode(errors="replace").strip()[-160:] for x in r.stdout.splitlines() if b"missing dependencies" in x})
