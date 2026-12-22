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
backup=$(realpath -m "$2")
[[ ! -e $backup/usr ]] || { echo "$backup already holds a backup; give a new directory" >&2; exit 1; }
source_directory=$(cd "$(dirname "$0")" && pwd)
guest_mesa=26.3.2
host_mesa=$(pacman -Q mesa | cut -d' ' -f2)
host_mesa=${host_mesa#*:}
host_mesa=${host_mesa%%-*}
[[ $host_mesa == "$guest_mesa" ]] || { echo "Host Mesa is $host_mesa, this script pins guest Turnip $guest_mesa; update the pins first" >&2; exit 1; }
cd "$1"
sha256sum --check <<'HASHES'
50828b9a1a0dd203c2623c3403f920210385a88dc82b2df31cbd3f3dff7792a6  vulkan-freedreno-1:26.3.2-2-x86_64.pkg.tar.zst
5f5e19372e119794958960e74b24712a86760b21f0dd1ef960393f7562cf1c75  lib32-vulkan-freedreno-1:26.3.2-2-x86_64.pkg.tar.zst
86eb10a6f7bf32d7fdcf10cbb370402290478c21ff7773956790ce437ba98236  libdisplay-info-0.4.0-1-x86_64.pkg.tar.zst
2a2ef8bdeafda0333adf590ff4172c41ebfb8cb2356befd3b6b0dbe4e382a923  lib32-libdisplay-info-0.4.0-3-x86_64.pkg.tar.zst
HASHES
overlay=/usr/local/share/odin-steam/guest/overlay
[[ -f $overlay/usr/lib/libvulkan_freedreno.so && -f $overlay/usr/lib32/libvulkan_freedreno.so ]] || { echo 'The overlay lacks the 64-bit or the 32-bit Turnip driver. An install made before 2026-11-23 has no 32-bit files: add them as docs/steam.md describes, or reinstall the guest.' >&2; exit 1; }
if pgrep -x steam >/dev/null; then echo 'Close Steam first' >&2; exit 1; fi

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
tar --force-local --zstd -xf ./vulkan-freedreno-1:26.3.2-2-x86_64.pkg.tar.zst -C "$stage" usr/lib/libvulkan_freedreno.so usr/share/licenses
tar --force-local --zstd -xf ./lib32-vulkan-freedreno-1:26.3.2-2-x86_64.pkg.tar.zst -C "$stage" usr/lib32/libvulkan_freedreno.so usr/share/licenses
tar --force-local --zstd -xf ./libdisplay-info-0.4.0-1-x86_64.pkg.tar.zst -C "$stage" usr/lib/libdisplay-info.so.0.4.0 usr/lib/libdisplay-info.so.4 usr/share/licenses
tar --force-local --zstd -xf ./lib32-libdisplay-info-0.4.0-3-x86_64.pkg.tar.zst -C "$stage" usr/lib32/libdisplay-info.so.0.4.0 usr/lib32/libdisplay-info.so.4 usr/share/licenses

install -d "$backup/usr/lib" "$backup/usr/lib32"
cp -a "$overlay/usr/lib/libvulkan_freedreno.so" "$backup/usr/lib/"
cp -a "$overlay/usr/lib32/libvulkan_freedreno.so" "$backup/usr/lib32/"

# From here a failure puts both previous drivers back and remounts the guest.
restore() {
    cp -a "$backup/usr/lib/libvulkan_freedreno.so" "$overlay/usr/lib/libvulkan_freedreno.so"
    cp -a "$backup/usr/lib32/libvulkan_freedreno.so" "$overlay/usr/lib32/libvulkan_freedreno.so"
    systemctl start odin-steam-guest.service || true
    echo 'Update failed. The previous drivers were restored.' >&2
}
trap 'restore; rm -rf "$stage"' ERR
systemctl stop odin-steam-guest.service
if mountpoint -q /usr/share/guestos/fex-mesa; then echo 'Guest tree is still mounted' >&2; false; fi
install -m 0755 "$stage/usr/lib/libvulkan_freedreno.so" "$overlay/usr/lib/libvulkan_freedreno.so"
install -m 0755 "$stage/usr/lib32/libvulkan_freedreno.so" "$overlay/usr/lib32/libvulkan_freedreno.so"
install -m 0755 "$stage/usr/lib/libdisplay-info.so.0.4.0" "$overlay/usr/lib/libdisplay-info.so.0.4.0"
ln -sfn libdisplay-info.so.0.4.0 "$overlay/usr/lib/libdisplay-info.so.4"
install -m 0755 "$stage/usr/lib32/libdisplay-info.so.0.4.0" "$overlay/usr/lib32/libdisplay-info.so.0.4.0"
ln -sfn libdisplay-info.so.0.4.0 "$overlay/usr/lib32/libdisplay-info.so.4"
cp -a "$stage/usr/share/licenses/." "$overlay/usr/share/licenses/"
"$source_directory/odin-steam-guest-mesa-check" "$host_mesa" "$overlay"
trap - ERR
install -D -m 0755 "$source_directory/odin-steam-guest-mesa-check" /usr/local/libexec/odin-steam-guest-mesa-check
systemctl start odin-steam-guest.service
/usr/local/libexec/odin-steam-guest-mesa-check
echo "Guest Turnip updated. Previous drivers are in $backup."
