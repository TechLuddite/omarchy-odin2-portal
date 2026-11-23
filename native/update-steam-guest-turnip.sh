#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Replace the x86 Turnip drivers in the Steam guest overlay installed by
# install-steam-guest.sh. Overlay layout adapted from Shuuri Labs / pocknix-os
# fex-rootfs ba1de097fb0e0df07bcb32f05dc8e957d62090bc. Retain
# licenses/pocknix-GPL-2.0.txt.
#
# The guest drivers must be the same Mesa release as the host `mesa` package.
# See docs/steam.md, "Keep guest and host Mesa on the same release".
# Close Steam first: the guest mount is stopped while the files change.
set -euo pipefail
[[ $EUID == 0 && $(uname -m) == aarch64 ]] || { echo 'Run as root on ARM64' >&2; exit 1; }
[[ $(tr -d '\0' </sys/firmware/devicetree/base/model) == 'AYN Odin 2 Portal' ]] || exit 1
[[ $# == 2 ]] || { echo 'Usage: update-steam-guest-turnip.sh VERIFIED_DOWNLOAD_DIRECTORY BACKUP_DIRECTORY' >&2; exit 2; }
backup=$2
source_directory=$(cd "$(dirname "$0")" && pwd)
guest_mesa=26.3.1
host_mesa=$(pacman -Q mesa | cut -d' ' -f2)
host_mesa=${host_mesa#*:}
host_mesa=${host_mesa%%-*}
[[ $host_mesa == "$guest_mesa" ]] || { echo "Host Mesa is $host_mesa, this script pins guest Turnip $guest_mesa; update the pins first" >&2; exit 1; }
cd "$1"
sha256sum --check <<'HASHES'
82c4752bb702300fbc5321fbb73a30b066ab803f8a7439b94dda2dcbb145b046  vulkan-freedreno-26.3.1-2-x86_64.pkg.tar.zst
22df62fba212bf34558440b9ec99fe6f9708c3ad6e3d79b58066d39786a7ec24  lib32-vulkan-freedreno-26.3.1-2-x86_64.pkg.tar.zst
HASHES
overlay=/usr/local/share/odin-steam/guest/overlay
[[ -f $overlay/usr/lib/libvulkan_freedreno.so && -f $overlay/usr/lib32/libvulkan_freedreno.so ]] || { echo 'Guest overlay drivers not found' >&2; exit 1; }
if pgrep -x steam >/dev/null; then echo 'Close Steam first' >&2; exit 1; fi

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
tar --zstd -xf vulkan-freedreno-26.3.1-2-x86_64.pkg.tar.zst -C "$stage" usr/lib/libvulkan_freedreno.so usr/share/licenses
tar --zstd -xf lib32-vulkan-freedreno-26.3.1-2-x86_64.pkg.tar.zst -C "$stage" usr/lib32/libvulkan_freedreno.so usr/share/licenses

systemctl stop odin-steam-guest.service
if mountpoint -q /usr/share/guestos/fex-mesa; then echo 'Guest tree is still mounted' >&2; exit 1; fi
install -d "$backup/usr/lib" "$backup/usr/lib32"
cp -a "$overlay/usr/lib/libvulkan_freedreno.so" "$backup/usr/lib/"
cp -a "$overlay/usr/lib32/libvulkan_freedreno.so" "$backup/usr/lib32/"
install -m 0755 "$stage/usr/lib/libvulkan_freedreno.so" "$overlay/usr/lib/libvulkan_freedreno.so"
install -m 0755 "$stage/usr/lib32/libvulkan_freedreno.so" "$overlay/usr/lib32/libvulkan_freedreno.so"
cp -a "$stage/usr/share/licenses/." "$overlay/usr/share/licenses/"
install -D -m 0755 "$source_directory/odin-steam-guest-mesa-check" /usr/local/libexec/odin-steam-guest-mesa-check
systemctl start odin-steam-guest.service
echo "Guest Turnip updated. Previous drivers are in $backup."
