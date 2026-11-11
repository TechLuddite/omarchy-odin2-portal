#!/bin/sh
# Concrete Portal-only plan: replace userdata with an ESP and native ext4 root.
#
# One-time and destructive: deleting GPT entry 17 (userdata) discards all
# Android user data. It was applied once to the maintainer's 1 TB Portal and is
# kept for reference. The pinned disk size and userdata geometry below are that
# device's; any other layout fails the checks before anything is written.
#
# Usage: partition-internal.sh --yes-destroy-userdata
# Without the flag the script runs the read-only checks, prints the planned
# actions and stops.
set -eu
confirm=
case "${1-}" in
    --yes-destroy-userdata) confirm=1 ;;
    '') ;;
    *) echo 'Usage: partition-internal.sh [--yes-destroy-userdata]' >&2; exit 2 ;;
esac
tool() { chroot /run/install-tools "/usr/bin/$@"; }
test "$(cat /proc/device-tree/model | tr -d '\000')" = 'AYN Odin 2 Portal'
test "$(cat /sys/class/block/sda/size)" = 1973878784
test "$(cat /sys/class/block/sda/queue/logical_block_size)" = 4096
test "$(cat /sys/class/block/sda17/start)" = 15662328
test "$(cat /sys/class/block/sda17/size)" = 1958216416
test "$(sed -n 's/^PARTNAME=//p' /sys/class/block/sda17/uevent)" = userdata
! awk '$1 ~ /^\/dev\/sd/ {found=1} END {exit !found}' /proc/mounts
cat <<'EOF_PLAN'
All checks passed. Planned actions on /dev/sda:
  1. Save the current table to /run/lun0-before.sfdisk
  2. Delete GPT entry 17 (userdata) and all data on it
  3. Create entry 17 OMARCHY_BOOT, FAT32 ESP, 7648 MiB to 8160 MiB
  4. Create entry 18 OMARCHY_ROOT, ext4, 8160 MiB to the end of the disk
  5. Re-read the table and verify both labels and the ESP size
Filesystems are not formatted.
EOF_PLAN
if [ -z "$confirm" ]; then
    echo 'Refusing to change the partition table without --yes-destroy-userdata' >&2
    exit 1
fi
tool sfdisk --dump /dev/sda > /run/lun0-before.sfdisk
tool parted -s /dev/sda rm 17
tool parted -s -a optimal /dev/sda mkpart OMARCHY_BOOT fat32 7648MiB 8160MiB
tool parted -s /dev/sda set 17 esp on
tool parted -s -a optimal /dev/sda mkpart OMARCHY_ROOT ext4 8160MiB 100%
tool partprobe /dev/sda
# BLKPG-created live partition nodes may omit PARTNAME until the next boot.
test "$(tool sfdisk --part-label /dev/sda 17)" = OMARCHY_BOOT
test "$(tool sfdisk --part-label /dev/sda 18)" = OMARCHY_ROOT
test "$(tool blockdev --getsize64 /dev/sda17)" = 536870912
tool sfdisk --json /dev/sda > /run/lun0-after.json
echo 'Partition table prepared; filesystems are not formatted yet.'
