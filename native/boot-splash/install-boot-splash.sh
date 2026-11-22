#!/bin/bash
# Install the Portal boot splash. Run as root from this directory:
#   ./install-boot-splash.sh <desktop-user>
# It writes no boot image, initramfs or kernel command line. See README.md.
set -euo pipefail

user=${1:?usage: install-boot-splash.sh <desktop-user>}
(( EUID == 0 )) || { echo "run as root" >&2; exit 1; }
[[ $(cat /etc/omarchy-native/model 2>/dev/null) == "AYN Odin 2 Portal" ]] || { echo "not a Portal" >&2; exit 1; }
home=$(getent passwd "$user" | cut -d: -f6)
[[ -d $home ]] || { echo "no home for $user" >&2; exit 1; }
src=$(cd "$(dirname "$0")" && pwd)

theme=/usr/share/plymouth/themes/odin-portal
install -d -m 0755 "$theme"
install -m 0644 "$src/odin-portal.plymouth" "$src/odin-portal.script" "$theme/"
install -d -m 0755 -o "$user" -g "$user" /var/lib/odin-boot-splash
ln -sfn /var/lib/odin-boot-splash/background.png "$theme/background.png"

install -D -m 0644 "$src/plymouth-start.conf" /etc/systemd/system/plymouth-start.service.d/10-odin-boot-splash.conf
install -D -m 0644 "$src/plymouth-quit.conf" /etc/systemd/system/plymouth-quit.service.d/10-odin-boot-splash.conf
install -D -m 0644 "$src/plymouth-quit-wait.conf" /etc/systemd/system/plymouth-quit-wait.service.d/10-odin-boot-splash.conf
install -D -m 0644 "$src/getty-tty1.conf" /etc/systemd/system/getty@tty1.service.d/10-odin-boot-splash.conf
install -D -m 0644 "$src/system-quiet.conf" /etc/systemd/system.conf.d/10-odin-boot-splash.conf
install -D -m 0755 "$src/odin-boot-splash-quit" /usr/local/libexec/odin-boot-splash-quit
install -D -m 0644 "$src/odin-boot-splash-quit.service" /etc/systemd/system/odin-boot-splash-quit.service
systemctl daemon-reload
systemctl enable odin-boot-splash-quit.service

install -D -m 0755 -o "$user" -g "$user" "$src/odin-boot-splash-sync" "$home/.local/bin/odin-boot-splash-sync"
install -D -m 0644 -o "$user" -g "$user" "$src/odin-boot-splash.path" "$home/.config/systemd/user/odin-boot-splash.path"
install -D -m 0644 -o "$user" -g "$user" "$src/odin-boot-splash.service" "$home/.config/systemd/user/odin-boot-splash.service"

echo "Installed. As $user: systemctl --user daemon-reload && systemctl --user enable --now odin-boot-splash.path && systemctl --user start odin-boot-splash.service"
