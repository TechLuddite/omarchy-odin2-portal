#!/bin/bash
# Install the October 13 inventory's 20 level-1 apps on the AYN Odin 2 Portal.
# Package phase: root, ./install-primary-apps.sh --packages
# Integration phase: desktop user, ./install-primary-apps.sh --user
# Omarchy integration follows basecamp/omarchy at
# 0534987009061cbe2dacdde4ad564092ab698d12 (MIT; see project CREDITS.md).
# Templates are read from the installed package, never changed in place.
set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }
case ${1:-} in
  --packages|--user) phase=$1 ;;
  *) die 'Usage: install-primary-apps.sh --packages (root) | --user (desktop user)' ;;
esac
(( $# == 1 )) || die 'Provide exactly one phase.'
[[ $(uname -m) == aarch64 ]] || die 'This installer is for native ARM64.'
[[ -r /sys/firmware/devicetree/base/model ]] || die 'Device model is unavailable.'
[[ $(tr -d '\0' </sys/firmware/devicetree/base/model) == 'AYN Odin 2 Portal' ]] ||
  die 'This installer is only for the AYN Odin 2 Portal.'

packages=(
  alacritty chromium dua-cli evince gnome-disk-utility helix imv kdenlive kitty
  lazygit libreoffice-fresh mpv mpv-mpris sushi system-config-printer
  signal-desktop tesseract tesseract-data-eng tmux vim xournalpp yt-dlp
)
companions=(cups cups-filters cups-pk-helper playerctl)
if [[ $phase == --packages ]]; then
  (( EUID == 0 )) || die 'Run the package phase through the authorized root maintenance connection.'
  # Catalog refresh/full upgrades are deliberately separate: this custom BSP
  # needs an inspected transaction. Do not edit the global sandbox policy.
  pacman -S --needed --noconfirm --disable-sandbox-filesystem "${packages[@]}" "${companions[@]}"
  # Socket activation makes the local printer manager usable without enabling
  # remote discovery, changing printer configuration, or installing any printer.
  systemctl enable --now cups.socket
  pacman -Q "${packages[@]}" "${companions[@]}"
  printf '%s\n' 'Packages installed. Run the --user phase as the desktop user, then test the apps.'
  exit 0
fi

(( EUID != 0 )) || die 'Run --user as the desktop user, never root.'
[[ $HOME == "$(getent passwd "$(id -u)" | cut -d: -f6)" ]] || die 'HOME must match the desktop user account.'
for package in "${packages[@]}" "${companions[@]}"; do
  pacman -Q "$package" >/dev/null || die "Install the package phase first: missing $package."
done
omarchy_source=/usr/share/omarchy
[[ -d $omarchy_source/applications ]] || die 'Installed Omarchy templates are unavailable.'
assets_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
window_rules_source="$assets_dir/primary-apps-window-rules.lua"
[[ -f $window_rules_source ]] || die 'Stage primary-apps-window-rules.lua beside this installer.'
luac -p "$window_rules_source"
hypr_config="$HOME/.config/hypr/hyprland.lua"
[[ -f $hypr_config ]] || die 'Expected user-owned Omarchy Hyprland Lua configuration is unavailable.'
# Match the read-only source snapshot inspected for this Portal integration.
# After an Omarchy update, review/re-pin these templates before using them.
sha256sum --check --status <<'EOF' || die 'Omarchy templates changed; review their new versions before integration.'
a7a75999f161c6a409ff4c5da26ad9c79fc1ffdd4e633aac87f972ad72fc85d4  /usr/share/omarchy/applications/imv.desktop
9844e9d22d1b4b9801965afea1eb250103cfc6f12e6e62e542ac47abd4b8094d  /usr/share/omarchy/applications/mpv.desktop
87eff5a90b051db922203e36e684d8110595eba0fbaedd3cdb789919f85074cf  /usr/share/omarchy/applications/foot.desktop
713703ba90ff8cd8d66eeb2804202e05e0c80c48e651ad00b9b7276f3d057683  /usr/share/omarchy/default/alacritty/Alacritty.desktop
3e341215143a2dd4f3cf5322b1a7d9e4c9f7a7f8f4fcded7bddc3f584a22d26d  /usr/share/omarchy/config/alacritty/alacritty.toml
1869e1ea69076ecdf513d5a5464a090c323e0f15244a2bbd3cc77fa2546d93b3  /usr/share/omarchy/config/kitty/kitty.conf
9c380727521e10468142ad9e3e333ae81bd6e369037b9c02cbad7c09e89ac5d5  /usr/share/omarchy/default/chromium/native-messaging-hosts/com.omarchy.copy_url.json
7860677c50b1a9fa4dc15222051bf60a01999ace7a81fc4a999672f31aa9c731  /usr/share/omarchy/default/chromium/native-messaging-hosts/com.omarchy.ytdlp.json
EOF
for helper in omarchy-launch-tui omarchy-chromium-copy-url-host omarchy-chromium-ytdlp-host; do
  command -v "$helper" >/dev/null || die "Missing Omarchy helper: $helper"
done

# Existing preferences/configurations remain intact. Backups are private and
# created lazily only when the repair below actually replaces an existing file.
umask 077
backup_dir="$HOME/.local/state/odin-primary-apps/backups/$(date -u +%Y%m%dT%H%M%SZ)-$$"
backup() {
  local target=$1 relative=${1#"$HOME"/}
  [[ -e $target || -L $target ]] || return 0
  mkdir -p -- "$backup_dir/$(dirname -- "$relative")"
  cp -a -- "$target" "$backup_dir/$relative"
}
copy_missing() {
  local source=$1 target=$2
  [[ -e $target || -L $target ]] && return 0
  [[ -f $source ]] || die "Missing packaged template: $source"
  mkdir -p -- "$(dirname -- "$target")"
  install -m644 -- "$source" "$target"
}
apps_dir="$HOME/.local/share/applications"
mkdir -p -- "$apps_dir"
copy_missing "$omarchy_source/applications/imv.desktop" "$apps_dir/imv.desktop"
copy_missing "$omarchy_source/applications/mpv.desktop" "$apps_dir/mpv.desktop"
copy_missing "$omarchy_source/default/alacritty/Alacritty.desktop" "$apps_dir/Alacritty.desktop"
copy_missing "$omarchy_source/applications/foot.desktop" "$apps_dir/foot.desktop"
# The Portal originally had only Foot and no explicit preference. With new
# terminals installed, lexical fallback would silently choose Alacritty.
# Preserve established Foot behavior while respecting any explicit user choice.
if [[ ! -e $HOME/.config/xdg-terminals.list && ! -L $HOME/.config/xdg-terminals.list ]]; then
  mkdir -p -- "$HOME/.config"
  printf '%s\n' '# Preserve the Portal default after installing alternative terminals.' 'foot.desktop' \
    >"$HOME/.config/xdg-terminals.list"
fi

# The mobile base previously shipped a hidden mpv override. Restore its drawer
# visibility without replacing other user customizations or MIME associations.
if rg -q '^NoDisplay=true$' "$apps_dir/mpv.desktop"; then
  backup "$apps_dir/mpv.desktop"
  sed 's/^NoDisplay=true$/NoDisplay=false/' "$apps_dir/mpv.desktop" >"$apps_dir/.mpv.desktop.$$"
  chmod 644 "$apps_dir/.mpv.desktop.$$"
  mv -- "$apps_dir/.mpv.desktop.$$" "$apps_dir/mpv.desktop"
fi

# imv does not ship its own icon. The Omarchy application asset is installed
# outside the theme search path; use it directly in the known stock override.
if rg -q '^Icon=imv$' "$apps_dir/imv.desktop"; then
  [[ -f $omarchy_source/applications/icons/imv.png ]] || die 'Missing Omarchy imv icon.'
  backup "$apps_dir/imv.desktop"
  sed 's|^Icon=imv$|Icon=/usr/share/omarchy/applications/icons/imv.png|' "$apps_dir/imv.desktop" >"$apps_dir/.imv.desktop.$$"
  chmod 644 "$apps_dir/.imv.desktop.$$"
  mv -- "$apps_dir/.imv.desktop.$$" "$apps_dir/imv.desktop"
fi

# Original small launchers use the existing terminal preference. Disk Usage
# starts in this user's home rather than recursively inspecting recovery/UFS.
# Desktop values escape the few characters treated specially by the format.
desktop_home=${HOME//\\/\\\\}
desktop_home=${desktop_home//$'\n'/\\n}
desktop_home=${desktop_home//$'\r'/\\r}
desktop_home=${desktop_home//$'\t'/\\t}
make_tui() {
  local filename=$1 name=$2 binary=$3 icon=$4 args=${5:-} target
  target="$apps_dir/$filename.desktop"
  [[ -e $target || -L $target ]] && return 0
  cat >"$target" <<EOF
[Desktop Entry]
Type=Application
Name=$name
TryExec=$binary
Exec=omarchy-launch-tui $binary$args
Path=$desktop_home
Icon=$icon
Terminal=false
Categories=Utility;
EOF
  chmod 644 "$target"
}
make_tui 'Disk Usage' 'Disk Usage' dua drive-harddisk ' i'
make_tui Lazygit Lazygit lazygit utilities-terminal
make_tui Tmux Tmux tmux utilities-terminal ' new-session -A -s main'

# Preserve package editor metadata/file arguments. Upgrade only an exact stub
# written by this installer's earlier version; unrelated user edits win.
editor_stub() {
  local name=$1 binary=$2
  cat <<EOF
[Desktop Entry]
Type=Application
Name=$name
TryExec=$binary
Exec=omarchy-launch-tui $binary
Path=$desktop_home
Icon=text-editor
Terminal=false
Categories=Utility;
EOF
}
wrap_editor() {
  local filename=$1 name=$2 binary=$3 legacy=$4 target source temporary
  target="$apps_dir/$filename.desktop"
  source="/usr/share/applications/$filename.desktop"
  [[ -f $source ]] || die "Missing installed editor desktop entry: $source"
  if [[ ! -e $target && ! -L $target ]] ||
      cmp -s -- "$target" <(editor_stub "$name" "$binary"); then
    temporary=$(mktemp "$apps_dir/.primary-editor.XXXXXX")
    python3 - "$source" "$binary" >"$temporary" <<'PY'
import pathlib, sys
source = pathlib.Path(sys.argv[1]).read_text()
in_main = False
replaced = {'Exec': 0, 'Terminal': 0}
for line in source.splitlines(keepends=True):
    if line.strip().startswith('['):
        in_main = line.strip() == '[Desktop Entry]'
    if in_main and line.startswith('Exec='):
        line = f'Exec=omarchy-launch-tui {sys.argv[2]} %F\n'
        replaced['Exec'] += 1
    elif in_main and line.startswith('Terminal='):
        line = 'Terminal=false\n'
        replaced['Terminal'] += 1
    print(line, end='')
if replaced != {'Exec': 1, 'Terminal': 1}:
    raise SystemExit('Expected one Exec/Terminal key in the editor Desktop Entry.')
PY
    backup "$target"
    chmod 644 "$temporary"
    mv -- "$temporary" "$target"
  fi
  # Arch's native Helix ID is capitalized. Retire only our exact old lowercase
  # duplicate, while preserving any independently customized lowercase entry.
  if [[ $legacy != "$filename" ]] &&
      cmp -s -- "$apps_dir/$legacy.desktop" <(editor_stub "$name" "$binary"); then
    backup "$apps_dir/$legacy.desktop"
    rm -- "$apps_dir/$legacy.desktop"
  fi
}
wrap_editor Helix Helix helix helix
wrap_editor vim Vim vim vim

# Copy only missing optional-terminal defaults. Existing terminal preferences,
# default browser/editor remain intact, and no theme refresh is run.
for terminal in alacritty kitty; do
  if [[ ! -e $HOME/.config/$terminal && ! -L $HOME/.config/$terminal ]]; then
    mkdir -p -- "$HOME/.config"
    cp -a -- "$omarchy_source/config/$terminal" "$HOME/.config/$terminal"
  fi
done
helix_theme="$HOME/.local/state/omarchy/current/theme/helix.toml"
if [[ -f $helix_theme ]]; then
  mkdir -p -- "$HOME/.config/helix/themes"
  if [[ ! -e $HOME/.config/helix/themes/omarchy.toml && ! -L $HOME/.config/helix/themes/omarchy.toml ]]; then
    ln -s -- "$helix_theme" "$HOME/.config/helix/themes/omarchy.toml"
  fi
  if [[ ! -e $HOME/.config/helix/config.toml && ! -L $HOME/.config/helix/config.toml ]]; then
    printf '%s\n' 'theme = "omarchy"' >"$HOME/.config/helix/config.toml"
  fi
else
  printf '%s\n' 'Helix rendered theme is absent; keeping the built-in theme until a normal theme change.' >&2
fi

# Some mobile layouts place the helpers in /usr/bin, while upstream installer
# templates assume /usr/share/omarchy/bin. Render only Chromium's manifests,
# preserving the extension IDs from the installed upstream JSON templates.
for host in copy_url ytdlp; do
  case $host in
    copy_url) helper=omarchy-chromium-copy-url-host ;;
    ytdlp) helper=omarchy-chromium-ytdlp-host ;;
  esac
  template="$omarchy_source/default/chromium/native-messaging-hosts/com.omarchy.$host.json"
  target="$HOME/.config/chromium/NativeMessagingHosts/com.omarchy.$host.json"
  mkdir -p -- "$(dirname -- "$target")"
  temporary=$(mktemp "$(dirname -- "$target")/.primary-host.XXXXXX")
  python3 - "$template" "$(command -v "$helper")" >"$temporary" <<'PY'
import json, pathlib, sys
manifest = json.loads(pathlib.Path(sys.argv[1]).read_text())
manifest['path'] = sys.argv[2]
print(json.dumps(manifest, indent=2))
PY
  if [[ -f $target ]] && cmp -s -- "$temporary" "$target"; then
    rm -- "$temporary"
  else
    backup "$target"
    chmod 644 "$temporary"
    mv -- "$temporary" "$target"
  fi
done
update-desktop-database "$apps_dir"

# Install this project's dialog-only override after the mobile window policy.
# Back up changed owned modules and the existing main config before edits.
window_rules_target="$HOME/.config/hypr/primary-apps.lua"
if [[ ! -f $window_rules_target ]] || ! cmp -s -- "$window_rules_source" "$window_rules_target"; then
  backup "$window_rules_target"
  rules_temporary=$(mktemp "$HOME/.config/hypr/.primary-apps.XXXXXX")
  install -m644 -- "$window_rules_source" "$rules_temporary"
  mv -- "$rules_temporary" "$window_rules_target"
fi
require_line='require("hypr.primary-apps")'
if ! rg -q '^[[:space:]]*require[[:space:]]*\([[:space:]]*["\x27]hypr\.primary-apps["\x27][[:space:]]*\)[[:space:]]*;?[[:space:]]*(--.*)?$' "$hypr_config"; then
  backup "$hypr_config"
  config_temporary=$(mktemp "$HOME/.config/hypr/.primary-config.XXXXXX")
  cat -- "$hypr_config" >"$config_temporary"
  printf '\n-- Portal primary app file-dialog sizing.\n%s\n' "$require_line" >>"$config_temporary"
  chmod 644 "$config_temporary"
  mv -- "$config_temporary" "$hypr_config"
fi
# An SSH environment omits the compositor's socket/signature. Import only
# needed session variables from the desktop user's already running manager;
# never shell-evaluate its output. Keep every returned config error visible.
python3 - <<'PY'
import os, subprocess
env = os.environ.copy()
manager = subprocess.check_output(['systemctl', '--user', 'show-environment'], text=True)
session_names = {'HYPRLAND_INSTANCE_SIGNATURE', 'WAYLAND_DISPLAY', 'DISPLAY',
                 'XDG_RUNTIME_DIR', 'DBUS_SESSION_BUS_ADDRESS', 'OMARCHY_PATH'}
for line in manager.splitlines():
    key, sep, value = line.partition('=')
    if sep and key in session_names:
        env[key] = value
if not env.get('HYPRLAND_INSTANCE_SIGNATURE'):
    raise SystemExit('No live Hyprland session: reload and check configerrors before accepting dialog rules.')
subprocess.run(['hyprctl', 'reload'], env=env, check=True)
result = subprocess.check_output(['hyprctl', 'configerrors'], env=env, text=True)
if result.strip():
    raise SystemExit('Hyprland configuration errors:\n' + result)
print('Hyprland reload/configerrors pass; reopen file dialogs to verify their bounds.')
PY
printf '%s\n' 'User launchers/themes/Chromium hosts ready; app workflows still require separate acceptance.'
[[ ! -d $backup_dir ]] || printf 'Private integration backups: %s\n' "$backup_dir"
