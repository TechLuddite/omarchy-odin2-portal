#!/bin/bash
# Native userspace bridge only. Does not modify kernel, DTB or boot files.
set -euo pipefail
assets=$(cd -- "$(dirname -- "$0")" && pwd)
[[ $(id -u) == 0 && $(uname -m) == aarch64 ]]
[[ $(tr -d '\0' < /sys/firmware/devicetree/base/model) == 'AYN Odin 2 Portal' ]]
install -d -m700 /var/backups/odin2-portal
backup=/var/backups/odin2-portal/rear-paddles-$(date -u +%Y%m%dT%H%M%S%NZ)
install -d -m700 "$backup"
binary=/usr/local/libexec/odin-rear-paddles
unit=/etc/systemd/system/odin-rear-paddles.service
for path in "$binary" "$unit"; do
    if [[ -e $path ]]; then cp -a "$path" "$backup/$(basename "$path")"; fi
done
was_active=$(systemctl is-active odin-rear-paddles.service || true)
was_enabled=$(systemctl is-enabled odin-rear-paddles.service 2>/dev/null || true)
printf '%s\n' "$was_active" "$was_enabled" > "$backup/prior-state"
cc -O2 -Wall -Wextra -Werror "$assets/odin-rear-paddles.c" -o "$backup/odin-rear-paddles.new"
rollback() {
    systemctl disable --now odin-rear-paddles.service || true
    for path in "$binary" "$unit"; do
        rm -f "$path"
        if [[ -e $backup/$(basename "$path") ]]; then cp -a "$backup/$(basename "$path")" "$path"; fi
    done
    systemctl daemon-reload
    if [[ $was_enabled == enabled ]]; then systemctl enable odin-rear-paddles.service; fi
    if [[ $was_active == active ]]; then systemctl start odin-rear-paddles.service; fi
}
trap rollback ERR
if systemctl cat odin-rear-paddles.service >/dev/null 2>&1; then
    systemctl stop odin-rear-paddles.service
fi
install -Dm755 "$backup/odin-rear-paddles.new" "$binary"
install -m644 "$assets/odin-rear-paddles.service" "$unit"
systemd-analyze verify "$unit"
systemctl daemon-reload
systemctl enable --now odin-rear-paddles.service
sleep 1
systemctl is-active --quiet odin-rear-paddles.service
trap - ERR
echo "Rear-paddle input bridge ready; rollback files: $backup"
