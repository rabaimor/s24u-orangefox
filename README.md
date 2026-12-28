# s24u-orangefox

OrangeFox, a recovery with a touch screen, for the Galaxy S24 Ultra, SM-S928B.
One command turns Samsung's firmware and OrangeFox's sources into a recovery that is ready for the phone, and checks it first.

**Where it stands, 2026-12-27:** OrangeFox R12.0, `fox_16.0`, runs on an SM-S928B with One UI 8.5 of July 2026 (S928BXXS6DZG1) installed: the screen, touch, adb as root, the log, the light.
A whole backup and flashing images from its menu work too. Installing a zip, MTP, sideload and fastbootd are built in and not tried yet.

**Ready to flash:** [the release](https://github.com/rabaimor/s24u-orangefox/releases/latest) is the very image that runs on that phone. Everything below is for building your own.

## What it is

A recovery is the small system beside Android that installs, saves and repairs it, and that still starts when Android doesn't.
Samsung's takes only what Samsung signed.
This one gives you a root shell, a file manager, backups and any image you want to write.

Its kernel, device trees and modules are Samsung's own, unchanged, out of the firmware you downloaded.
Nothing of Samsung's is in here.

## What you need

- An SM-S928B whose bootloader is unlocked, [as this guide does it](https://github.com/rabaimor/s24u-unlock), and [docs/lock.md](docs/lock.md) read, since some things lock and erase it again.
- Samsung's firmware for the very build that is on the phone, the whole zip.
- A Linux computer, x86-64, with 100 GB free and 16 GB of memory or more, Python 3.11 or newer, and these programs:

| Program | Package |
|---|---|
| `lz4` | lz4 |
| `git`, `repo` | git and repo; `repo` fetches the sources |
| `adb` | android-tools |
| `odin4` | Samsung's own flasher for Linux, for the first time alone |
| `lsusb`, `script` | usbutils and util-linux, for the same |

No step needs root on the computer.

## Using it

Copy the settings and fill in the two at the top:

```sh
cp config.default config
```

Then, for every build:

```sh
./build
```

The first run fetches 49 GB of sources and builds everything, which takes hours on a small computer.
Later runs take minutes.
Only a run without a single BAD leaves a finished folder: the image, a tar for Download mode, Samsung's own recovery as the way back, the checksums and a report.

[docs/flash.md](docs/flash.md) is the way onto the phone, and the way back:

| Line | What it does |
|---|---|
| `./flash <folder>` | the first time, over Download mode |
| `./update <folder>` | later, from inside the running OrangeFox, over adb |
| `./flash <folder> back` | Samsung's recovery again |

## What is different from any OrangeFox

- **A guard.** An unlocked S24 Ultra hangs on one partition, `toolsfv`. That one and the bootloader's others turn read-only before OrangeFox starts, and a patch keeps OrangeFox from lifting that again.
- **adb is open and root,** from the start and to any computer. Whoever holds the phone and a cable has the phone; that is true of any recovery on an unlocked one.
- **`/data` is taken as plain f2fs.** An encrypted `/data` can't be opened: its key sits in Samsung's security chip. "Format Data" makes a plain one, which the recovery then reads and saves whole. A system that encrypts `/data` again shuts it out again.
- **The light has two levels,** one for the dark and one to find things. Each tap goes on: low, high, off.
- **A custom font, optional:** it joins OrangeFox's seven in the menu, and is the one it starts with.

The phone doesn't vibrate in it, and OrangeFox's own updates are off, since they know nothing of this phone.

## What it checks

- The image is Samsung's in everything but the ramdisk: header, kernel, device trees, every module.
- It ends in an AVB footer whose hash is right. The bootloader refuses a recovery without one, unlocked or not.
- This project's files and patches are in it, and the programs they need.
- The font menu's files are all there.
- No step of the build missed a module.

The image is signed with Android's public test key.
Unlocked, the bootloader takes any key; so the signature protects nothing, it only has to be there.

## The rest

| Path | What it is |
|---|---|
| [docs/flash.md](docs/flash.md) | onto the phone, a new version, the way back |
| [docs/lock.md](docs/lock.md) | what locks and erases an unlocked S24 Ultra again |
| [docs/how.md](docs/how.md) | what was read and measured |
| [AGENTS.md](AGENTS.md) | the rules every change follows |
| `device/` | the device tree, laid into OrangeFox's sources |
| `patches/` | four small changes to those sources |
| `manifest.xml` | the very state of the sources this was tried with |
| `lib/` | the build's parts, each with its use in its first lines |

## From others

- [OrangeFox](https://orangefox.download) and [TWRP](https://twrp.me), whose recovery this is; the patches to it are under its license, GPL-3.0.
- The device tree is Apache-2.0. The settings for the screen's brightness, the frame rate and the blanking at the start come from TeamWin's `android_device_samsung_e3q` and Gaboxcore's OrangeFox tree, its shape from OrangeFox's own `mondrian`.

## Licence

GPL-3.0 or later, in [LICENSE](LICENSE): use it, change it, pass it on, and what you pass on stays open.
The device tree in `device/` stays Apache-2.0.

This is not made or endorsed by Samsung, OrangeFox or TeamWin.
