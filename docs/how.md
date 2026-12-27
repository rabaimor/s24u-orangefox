# How it is known

What stands behind the choices, each with how it is known.

## The image

- `recovery` is 110,034,944 bytes (Samsung's PIT). The image has header version 2, its own kernel 6.1.145, device trees and an LZ4 ramdisk with 406 modules (measured, S928BXXS6DZG1).
- Unlocked, the bootloader holds a recovery against the image's own AVB footer alone, never against `vbmeta`, and takes any key. Without a readable footer it refuses (read, in S928BXXS4BYH2's LinuxLoader).
- `/metadata` and `/data` are f2fs; Samsung encrypts `/data` by file and by metadata, with keys its security chip wraps (read, `vendor_boot`'s `fstab.qcom`).

## The phone

- The kernel turns every program a marked parent starts into user 2000 (`kdp_restrict_fork`), and Samsung's hypervisor marks what runs from `/system/bin/adbd`. The same `adbd` from another path stays root (measured). So the image runs it from `/sbin/adb.d`.
- `logd` aborts without a task profile named `SCHED_SP_BACKGROUND`; an empty one is enough (measured).
- The rear light is `torch-sec1`, 20 mA a level (read, `leds-s2mpb02.ko`). The levels here are 2 and 10; the file `/dev/flashlight/levels` names them, any number of them.
- OrangeFox's `Unlock_Block_Partitions` clears the read-only mark of every partition at its start (measured), hence the patch.

## The build

- With every one of the 10,207 `Android.bp` files, Soong's analysis takes over 8 GB of memory and stalls on a computer with 24. With 4,057, as `lib/prune.py` leaves them, it peaks at 7.35 GB (measured). The whole was never tried on a larger one.
- The analysis runs with an empty environment; the patch `build-soong-go-memory` lets Go's two memory settings through.
- A small change takes about two minutes on 12 jobs, everything 14 minutes; on 4 slow cores it would have taken half a day (measured, the last one stopped at a third).

## The font

- OrangeFox names a font by a key and looks for `<key>-Regular.ttf` and `<key>-Medium.ttf` (read, `customization.xml`).
- When what you choose equals the fonts it starts with, it erases your choice instead of writing it. So with another font at the start, that comparison has to change too, or OrangeFox's own two could never be chosen again.
- The terminal takes your font as well when all its characters are one width.
