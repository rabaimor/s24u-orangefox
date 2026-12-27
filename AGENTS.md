# AGENTS.md

Read before changing anything here.

## The rules

- **What could lock the phone is never risked.** [docs/lock.md](docs/lock.md) binds every script and every line in the documents. Only the partition `recovery` is ever written, by `flash` and by `lib/put.sh`.
- **The guard stays.** `bootloader-ro.sh` runs before the recovery, and `patches/recovery-keep-readonly.patch` keeps the recovery from undoing it. A build without both is a BAD.
- **Nothing is ever appended to the image,** `FOX_USE_SAMSUNG_SPECIAL` included: the bootloader looks for the AVB footer in the last 64 bytes.
- **Everything but the ramdisk is Samsung's,** unchanged.
- **Nobody's files are in here:** not Samsung's, not a serial number. A finished image holds Samsung's kernel and modules, so it isn't part of this project either.
- **The sources are changed by `patches/` alone,** never by hand; `device/` is laid in by the build.
- **A check that can't run is a BAD,** never a silent skip.
- **A claim says how it is known:** measured on the phone or on the files, read in a source, reported by others, or inferred.
- **No path, host or name of anyone's setup** outside `config`, which git doesn't track.
- **Small files,** each opening with what it is for.

## A new firmware of Samsung's

1. Its zip into `config`, then `./build`. The kernel, the modules, the command line and the dates come out of it by themselves.
2. A BAD in the header names a line in `device/BoardConfig.mk`. A new partition size is there too.
3. The date and the build in the README's "Where it stands", once it ran on the phone.

## A new state of OrangeFox

1. `NEWEST=yes` in `config`, then `./build`.
2. A patch that no longer fits, or a font menu that changed, stops the build and says which.
3. "Modules missing" means `lib/prune.py` cuts a folder the build now needs: its path goes into `KEEP`.
4. Once it ran on the phone: `repo manifest -r -o` over `manifest.xml`.

## Trying it

- `lib/checks.py <Samsung's recovery.img> <an image>` holds any image against Samsung's.
- `lib/image.py <image>` says what is in one, and lays its files out.
- `lib/put.sh` runs on plain files with `BY=<folder>` and `DROP=/dev/null`, and stand-ins for `blockdev`, `getprop` and `id`.
- Python is forbidden inside Android's build, so what needs it runs before.
