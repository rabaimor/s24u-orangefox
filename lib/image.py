#!/usr/bin/env -S python3 -I -B
"""A recovery image taken apart: header, parts, AVB footer, ramdisk.

  lib/image.py <recovery.img>            what is in it
  lib/image.py <recovery.img> <folder>   the same, and the ramdisk's files laid there"""
import hashlib
import os
import stat
import struct
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from common import Stop, read

HEAD = "<8s10I16s512s32s1024s"
LZ4 = bytes.fromhex("02214c18")
PARTS = ("kernel", "ramdisk", "second", "recovery_dtbo", "dtb")


class Image:
    def __init__(self, path):
        d = self.body = read(path)
        if d[:8] != b"ANDROID!":
            raise Stop(f"{path} is no Android boot image")
        v = struct.unpack_from(HEAD, d, 0)
        at = struct.calcsize(HEAD)
        dtbo, _, size = struct.unpack_from("<IQI", d, at)
        dtb, dtb_addr = struct.unpack_from("<IQ", d, at + 16)
        page = v[8]
        self.header = dict(kernel_addr=v[2], ramdisk_addr=v[4], second_size=v[5], second_addr=v[6], tags_addr=v[7],
                           page=page, version=v[9], os_version=v[10], name=v[11].rstrip(b"\0").decode(),
                           cmdline=(v[12].rstrip(b"\0") + v[14].rstrip(b"\0")).decode(), header_size=size, dtb_addr=dtb_addr)
        if v[9] != 2:
            raise Stop(f"{path}: header version {v[9]}, this knows 2 alone")
        self.parts, p = {}, page
        for name, n in zip(PARTS, (v[1], v[3], v[5], dtbo, dtb)):
            self.parts[name] = d[p:p + n]
            p += (n + page - 1) // page * page
        self.end = p
        self._files = None

    def os_version(self):
        """As mkbootimg takes them: "14.0.0", "2026-07" """
        o = self.header["os_version"]
        return "%d.%d.%d" % (o >> 25, o >> 18 & 127, o >> 11 & 127), "%d-%02d" % ((o >> 4 & 127) + 2000, o & 15)

    def footer(self):
        """What the AVB footer says, and whether its hash is the image's own; None without one."""
        d = self.body
        if d[-64:-60] != b"AVBf":
            return None
        _, _, whole, off, size = struct.unpack_from(">IIQQQ", d, len(d) - 60)
        b = d[off:off + size]
        h = struct.unpack_from(">4sIIQQIQQQQQQQQQQQII", b, 0)
        q = 256 + h[3] + h[14]
        end = q + h[15]
        while q < end:
            tag, n = struct.unpack_from(">QQ", b, q)
            y = b[q + 16:q + 16 + n]
            q += 16 + n
            if tag == 2:
                length, = struct.unpack_from(">Q", y, 0)
                name, salt, digest = struct.unpack_from(">III", y, 40)
                z = 116
                name, salt, digest = y[z:z + name], y[z + name:z + name + salt], y[z + name + salt:z + name + salt + digest]
                return dict(partition=name.decode(), algorithm=h[5],
                            hash_ok=length == whole and hashlib.sha256(salt + d[:length]).digest() == digest)
        return None

    def files(self):
        """The ramdisk: path -> (mode, content, a link's target for a link)"""
        if self._files is not None:
            return self._files
        r = self.parts["ramdisk"]
        if r[:4] != LZ4:
            raise Stop("the ramdisk is not packed as Samsung packs it")
        raw = subprocess.run(["lz4", "-dc"], input=r, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True).stdout
        out, p = {}, 0
        while raw[p:p + 6] == b"070701":
            f = [int(raw[p + 6 + 8 * i:p + 14 + 8 * i], 16) for i in range(13)]
            name = raw[p + 110:p + 109 + f[11]].decode()
            at = (p + 110 + f[11] + 3) & ~3
            p = (at + f[6] + 3) & ~3
            if name == "TRAILER!!!":
                self._files = out
                return out
            out[name.lstrip("/")] = f[1], raw[at:at + f[6]]
        raise Stop("the ramdisk breaks off")


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    i = Image(sys.argv[1])
    for k, v in i.header.items():
        print(f"{k:14} {v}")
    print(f"{'os, patch':14} {' '.join(i.os_version())}")
    for k, v in i.parts.items():
        print(f"{k:14} {len(v):>10} {hashlib.sha256(v).hexdigest()}")
    print(f"{'free':14} {len(i.body) - i.end:>10}\n{'footer':14} {i.footer()}\n{'files':14} {len(i.files())}")
    if len(sys.argv) == 3:
        top = os.path.abspath(sys.argv[2])
        os.makedirs(top)
        for name, (mode, body) in i.files().items():
            to = os.path.normpath(os.path.join(top, name))
            if not to.startswith(top + os.sep) or not stat.S_ISREG(mode):
                continue                        # links and folders are named in files.txt alone
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(to, "wb") as f:
                f.write(body)
        with open(top + ".txt", "w") as f:
            f.writelines(f"{m:o} {len(b)} {n}{' -> ' + b.decode() if stat.S_ISLNK(m) else ''}\n" for n, (m, b) in sorted(i.files().items()))


if __name__ == "__main__":
    main()
