#!/system/bin/sh
# Turns the bootloader's partitions read-only in the kernel, before the recovery
# itself starts: a write to one of them would take the unlock away, toolsfv
# above all, which holds the bootloader that opened it. By Samsung's BL package,
# less vbmeta, which is written on purpose.
# One of them writable again, on purpose:  blockdev --setrw /dev/block/by-name/<name>
# What this did:                           cat /dev/bootloader-ro
out=/dev/bootloader-ro
: > $out
for p in toolsfv abl xbl xbl_b xbl_config xbl_config_b xbl_ramdump uefi uefisecapp imagefv \
         tz tz_kg tziccc hdm hyp keymaster storsec secdata vk em bksecapp devcfg qupfw apdp \
         aop aop_config cpucp cpucp_dtb shrm dsp apnhlos; do
	d=/dev/block/by-name/$p
	if [ ! -e $d ]; then r=missing
	elif blockdev --setro $d && [ "$(blockdev --getro $d)" = 1 ]; then r=read-only
	else r=WRITABLE
	fi
	echo "$p $r" >> $out
done
echo "bootloader-ro: $(grep -c read-only $out) read-only, $(grep -c missing $out) missing, $(grep -c WRITABLE $out) writable; $(head -1 $out)" > /dev/kmsg
