#
# Copyright (C) 2024 The Android Open Source Project
# Copyright (C) 2024 The TWRP Open Source Project
# Copyright (C) 2026 The OrangeFox e3q port
#
# SPDX-License-Identifier: Apache-2.0
#

export ALLOW_MISSING_DEPENDENCIES=true

if [ "$1" = "e3q" ] || [ "$FOX_BUILD_DEVICE" = "e3q" ]; then
	export FOX_SAMSUNG_DEVICE=1
	export FOX_BUILD_TYPE=Unofficial
	export FOX_DISABLE_UPDATEZIP=1
	export FOX_USE_BASH_SHELL=1
	export FOX_USE_TAR_BINARY=1
	export FOX_USE_SED_BINARY=1
	export FOX_RECOVERY_INSTALL_PARTITION=/dev/block/bootdevice/by-name/recovery
	export FOX_RECOVERY_BOOT_PARTITION=/dev/block/bootdevice/by-name/boot
	# Lays your own font over the ramdisk, or OrangeFox's again.
	export FOX_LOCAL_CALLBACK_SCRIPT=$PWD/device/samsung/e3q/own-font.sh
	# It would append to the image and hide the AVB footer from the bootloader.
	unset FOX_USE_SAMSUNG_SPECIAL
fi
