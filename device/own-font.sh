#!/bin/bash
# OrangeFox's build calls this with the finished ramdisk's folder, right before
# it is packed. It lays own-font/ over it, which lib/fonts.py made beforehand.
[ "$2" = "--first-call" ] || exit 0
here=$(dirname "$0")/own-font
[ -f "$here/fonts.txt" ] && [ -d "$1/twres/fonts" ] || exit 0
for f in "$1"/twres/fonts/*.ttf; do
	grep -qxF "$(basename "$f")" "$here/fonts.txt" || rm -f "$f"
done
cp -r "$here/twres" "$1/"
