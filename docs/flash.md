# Onto the phone, and back

Read [lock.md](lock.md) first.
Your data stays; "Format Data" is a step of its own, in OrangeFox, and only on your tap.

## The first time, over Download mode

Before:

- The phone runs the very Samsung build the folder is named after: `adb shell getprop ro.build.version.incremental`.
- Auto Blocker is off, or Download mode takes nothing: `adb shell settings get secure rampart_main_switch_enabled` says `0`.
  Its option "Turn on automatically" is off too, or it comes back by itself after 30 minutes: `rampart_auto_enabled_switch_enabled` says `0` as well (both read in Samsung's app).
- The battery is over 60 %.

Then, with the cable in, no keys held:

```sh
adb reboot download
./flash <finished folder>
```

It writes `recovery` alone and leaves the phone in Download mode.

**Go into OrangeFox right away, before Android starts.**
Samsung's Android holds a service that puts Samsung's recovery back at every start (read, `install-recovery.sh`).
If that happens, nothing is lost: flash again.

1. Hold Volume down and the side button until the screen goes black.
2. At once hold Volume up and the side button, with the cable in, until OrangeFox comes.

Never hold Volume up on Download mode's warning screen: [lock.md](lock.md) says why.

## See that it is right

| Line | Right is |
|---|---|
| `adb shell id` | `uid=0(root)` |
| `adb shell cat /dev/bootloader-ro` | `read-only` in every line |
| `adb shell blockdev --getro /dev/block/by-name/toolsfv` | `1` |

## A new version, from inside

With OrangeFox running and the cable in:

```sh
./update <finished folder>
adb reboot recovery
```

The phone checks the image's checksum before it writes and reads the partition back after.
If it says BAD, don't restart: the running OrangeFox lives in memory, so it can write again.

## Your font

It shows from the first start on.
Another choice in OrangeFox's menu is kept on the phone and wins over it, after an update too, until you pick yours there.

## If OrangeFox doesn't come up

Android doesn't need it and starts as before.
Download mode by `adb reboot download` works as well, so another image or Samsung's can go in.

## The way back

```sh
adb reboot download
./flash <finished folder> back
```
