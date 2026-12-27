#!/bin/bash
# Builds the recovery inside the checkout.   make.sh <checkout> <folder for temporary files> <jobs>
cd "${1:?the checkout}" || exit 1
export FOX_BUILD_DEVICE=e3q ALLOW_MISSING_DEPENDENCIES=true LC_ALL=C.UTF-8
export TMPDIR=${2:?a folder} USE_CCACHE=0; mkdir -p "$TMPDIR"
# No Windows tools: they double the host's modules.
export FOX_NO_HOST_CROSS=1 NINJA_HIGHMEM_NUM_JOBS=1
source build/envsetup.sh
source device/samsung/e3q/vendorsetup.sh e3q
lunch twrp_e3q-bp2a-eng || exit 2
# OrangeFox changes the ramdisk's folder in place: have it laid and packed anew.
rm -f "$OUT/recovery.img" "$OUT/obj/PACKAGING/recovery_intermediates/ramdisk_files-timestamp"
m "-j${3:-4}" recoveryimage
