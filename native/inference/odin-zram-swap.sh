#!/bin/bash
# SPDX-License-Identifier: MIT
# Configure an 8 GiB zstd-compressed zram swap device on the AYN Odin 2 Portal.
set -euo pipefail

ZRAM_DEV=/dev/zram0
ZRAM_SIZE=${ODIN_ZRAM_SIZE:-8G}
ZRAM_ALGO=${ODIN_ZRAM_ALGO:-zstd}
ZRAM_PRIORITY=${ODIN_ZRAM_PRIORITY:-100}
OWNER_FILE=/run/odin-zram-swap.owned

rollback_start() {
  if grep -q "^${ZRAM_DEV}[[:space:]]" /proc/swaps 2>/dev/null; then
    /usr/bin/swapoff "$ZRAM_DEV" 2>/dev/null || true
  fi
  if [[ -w /sys/block/zram0/reset ]]; then
    echo 1 > /sys/block/zram0/reset 2>/dev/null || true
  fi
  rm -f "$OWNER_FILE"
}

case "${1:-start}" in
  start)
    if grep -q "^${ZRAM_DEV}[[:space:]]" /proc/swaps; then
      if [[ -f "$OWNER_FILE" ]]; then
        /usr/bin/sysctl -q -w vm.page-cluster=0 vm.swappiness=100
        exit 0
      fi
      echo "odin-zram-swap: $ZRAM_DEV is already active as swap under another owner" >&2
      exit 1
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
    if [[ -r /sys/block/zram0/disksize ]]; then
      cur_size=$(/usr/bin/cat /sys/block/zram0/disksize)
      if [[ "$cur_size" != "0" ]] && [[ ! -f "$OWNER_FILE" ]]; then
        echo "odin-zram-swap: $ZRAM_DEV is already initialized (disksize=$cur_size) by another owner" >&2
        exit 1
      fi
    fi
    trap rollback_start ERR
    if [[ -w /sys/block/zram0/reset ]]; then
      echo 1 > /sys/block/zram0/reset 2>/dev/null || true
    fi
    /usr/bin/zramctl "$ZRAM_DEV" --algorithm "$ZRAM_ALGO" --size "$ZRAM_SIZE"
    /usr/bin/mkswap -L odin-zram0 "$ZRAM_DEV" >/dev/null
    /usr/bin/swapon --priority "$ZRAM_PRIORITY" "$ZRAM_DEV"
    /usr/bin/sysctl -q -w vm.page-cluster=0 vm.swappiness=100
    printf '%s\n' "$ZRAM_DEV" > "$OWNER_FILE"
    trap - ERR
    ;;
  stop)
    if [[ ! -f "$OWNER_FILE" ]]; then
      exit 0
    fi
    if grep -q "^${ZRAM_DEV}[[:space:]]" /proc/swaps; then
      /usr/bin/swapoff "$ZRAM_DEV" || true
    fi
    if ! grep -q "^${ZRAM_DEV}[[:space:]]" /proc/swaps && [[ -w /sys/block/zram0/reset ]]; then
      echo 1 > /sys/block/zram0/reset 2>/dev/null || true
    fi
    rm -f "$OWNER_FILE"
    ;;
  *)
    echo "Usage: $0 {start|stop}" >&2
    exit 2
    ;;
esac
