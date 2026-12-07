#!/bin/bash
# SPDX-License-Identifier: MIT
# Configure an 8 GiB zstd-compressed zram swap device on the AYN Odin 2 Portal.
set -euo pipefail

ZRAM_DEV=/dev/zram0
ZRAM_SIZE=${ODIN_ZRAM_SIZE:-8G}
ZRAM_ALGO=${ODIN_ZRAM_ALGO:-zstd}
ZRAM_PRIORITY=${ODIN_ZRAM_PRIORITY:-100}

case "${1:-start}" in
  start)
    if grep -q "^${ZRAM_DEV}[[:space:]]" /proc/swaps; then
      exit 0
    fi
    /usr/bin/modprobe zram
    if [[ ! -b "$ZRAM_DEV" ]] && [[ -r /sys/class/zram-control/hot_add ]]; then
      /usr/bin/cat /sys/class/zram-control/hot_add >/dev/null
    fi
    /usr/bin/udevadm settle --timeout=10 || true
    for _ in $(seq 1 50); do
      [[ -b "$ZRAM_DEV" ]] && break
      sleep 0.1
    done
    if [[ ! -b "$ZRAM_DEV" ]]; then
      echo "odin-zram-swap: $ZRAM_DEV did not appear" >&2
      exit 1
    fi
    if [[ -w /sys/block/zram0/reset ]]; then
      echo 1 > /sys/block/zram0/reset 2>/dev/null || true
    fi
    /usr/bin/zramctl "$ZRAM_DEV" --algorithm "$ZRAM_ALGO" --size "$ZRAM_SIZE"
    /usr/bin/mkswap -L odin-zram0 "$ZRAM_DEV" >/dev/null
    /usr/bin/swapon --priority "$ZRAM_PRIORITY" "$ZRAM_DEV"
    /usr/bin/sysctl -q -w vm.page-cluster=0 vm.swappiness=100
    ;;
  stop)
    if grep -q "^${ZRAM_DEV}[[:space:]]" /proc/swaps; then
      /usr/bin/swapoff "$ZRAM_DEV"
    fi
    if [[ -w /sys/block/zram0/reset ]]; then
      echo 1 > /sys/block/zram0/reset 2>/dev/null || true
    fi
    ;;
  *)
    echo "Usage: $0 {start|stop}" >&2
    exit 2
    ;;
esac
