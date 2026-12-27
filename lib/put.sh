#!/system/bin/sh
# On the phone, inside a running OrangeFox: a new recovery into its partition,
# and nowhere else. update brings it here.   put.sh <image> <its sha256>
by=${BY:-/dev/block/by-name}
image=$1 want=$2
to=$by/recovery keep=$by/toolsfv
sum() { sha256sum "$1" | cut -d' ' -f1; }
stop() { echo "STOP, nothing was written: $1"; echo "END 1"; exit 1; }
[ "$(id -u)" = 0 ] || stop "not root"
[ "$(getprop ro.product.system.device)" = e3q ] || stop "no OrangeFox for the e3q runs here"
[ -e "$to" ] && [ -e "$keep" ] || stop "a partition is missing"
[ "$(readlink -f "$to")" != "$(readlink -f "$keep")" ] || stop "two names for one partition"
[ "$(blockdev --getsize64 "$to")" = "$(stat -c %s "$image")" ] || stop "the image hasn't the partition's size"
[ "$(sum "$image")" = "$want" ] || stop "the image's checksum differs"
blockdev --setro "$keep"
[ "$(blockdev --getro "$keep")" = 1 ] || stop "toolsfv can't be made read-only"
[ "$(blockdev --getro "$to")" = 0 ] || stop "recovery is read-only"
before=$(sum "$keep")
echo "toolsfv is read-only, $before"
echo "recovery was $(sum "$to")"
dd if="$image" of="$to" bs=1048576 conv=notrunc,fsync 2>&1
sync
blockdev --flushbufs "$to"
echo 3 > "${DROP:-/proc/sys/vm/drop_caches}"
now=$(sum "$to")
[ "$(sum "$keep")" = "$before" ] || { echo "BAD: toolsfv CHANGED. Don't restart: write its earlier content back first"; echo "END 1"; exit 1; }
echo "toolsfv is unchanged"
if [ "$now" = "$want" ]; then echo "recovery is the new one, $now"; echo "END 0"
else echo "BAD: recovery reads back as $now. Don't restart; run this again"; echo "END 1"; exit 1
fi
