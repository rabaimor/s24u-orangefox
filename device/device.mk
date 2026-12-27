#
# Copyright (C) 2024 The Android Open Source Project
# Copyright (C) 2024 The TWRP Open Source Project
# Copyright (C) 2026 The OrangeFox e3q port
#
# SPDX-License-Identifier: Apache-2.0
#

# Android 14 is what the phone shipped with.
BOARD_SHIPPING_API_LEVEL := 34
PRODUCT_SHIPPING_API_LEVEL := 34

PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := false
RELAX_USES_LIBRARY_CHECK := true

# One slot: no A/B.
AB_OTA_UPDATER := false

PRODUCT_PACKAGES += fastbootd

PRODUCT_SOONG_NAMESPACES += $(DEVICE_PATH)

# recovery/root under it goes into the ramdisk as it is.
TARGET_RECOVERY_DEVICE_DIRS += $(DEVICE_PATH)/twrp
