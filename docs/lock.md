# What locks an unlocked S24 Ultra again

A lock erases the phone, and then it takes only Samsung's own images.
In brackets stands how each thing is known: "read" in the bootloader's code or a source, "measured" on a phone, "inferred" a conclusion from the two.

## Which bootloader runs decides it

Samsung's bootloaders of One UI 8 and later set the lock again at every start (read, in July 2026's S928BXXS6DZG1).
So an unlocked S24 Ultra stays unlocked only while an older bootloader runs.

On a phone opened [the way of this guide](https://github.com/rabaimor/s24u-unlock), that older bootloader lies in the partition `toolsfv`.
If it goes from there, the phone's own bootloader starts instead, locks the phone and erases it (inferred).
A broken file there is worse than a lock: no Android and no Download mode (inferred).

## What would do it

| What | How to stay clear |
|---|---|
| A Samsung package with a bootloader, the `BL` part, or a Samsung update | never flash one; `./flash` takes only a tar with `recovery.img` alone |
| Anything written into `toolsfv` or another bootloader partition, or over the whole disk | the guard below stops the first; check the name in every `dd` line |
| The lock question in Download mode's warning screen | a long press of Volume up opens it, and one more press locks and erases; enter Download mode by `adb reboot download`, which skips that screen |

Writing `recovery` doesn't: the lock stands in the phone's secure storage, and only the lock screen writes it (read, in S928BXXS4BYH2).

## The guard

Before OrangeFox starts, `bootloader-ro.sh` turns 31 partitions read-only in the kernel: those of Samsung's bootloader package and `xbl_b`, `toolsfv` first.
A write to one of them then ends in "Operation not permitted".

OrangeFox lifts every such mark at its start and after installs.
The patch `recovery-keep-readonly` makes it leave these alone; all 31 stayed read-only after its start and after mounts (measured), and after an install or a restore (read, not tried).

| Line | What it does |
|---|---|
| `adb shell cat /dev/bootloader-ro` | what the guard did at this start |
| `adb shell blockdev --getro /dev/block/by-name/toolsfv` | `1`: read-only now |
| `adb shell blockdev --setrw /dev/block/by-name/<name>` | one of them writable again, on purpose, until the next restart |

A write over the whole disk, `/dev/block/sda`, goes past it.
So does a program with root that lifts the mark first.
