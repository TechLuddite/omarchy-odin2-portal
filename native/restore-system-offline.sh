#!/bin/sh
# Offline file recovery for the Portal's verified system archive; HOME and boot
# are deliberately outside the six restored trees. Uses proven RAM BusyBox
# plus the separately verified portable GNU tar bundle. No services are started.
set -eu
PATH=/usr/bin:/bin:/usr/sbin:/sbin
export PATH
unset LD_PRELOAD LD_LIBRARY_PATH LD_AUDIT GLIBC_TUNABLES
umask 077

fail() { echo "Recovery refused: $*" >&2; exit 1; }
usage() {
  echo 'Usage: restore-system-offline.sh inspect|stage|activate TARGET BANK_ID TAR_BUNDLE RAW_TAR_SHA256 RAW_TAR_BYTES [--fixture]' >&2
  exit 2
}
[ "$#" -eq 7 ] || [ "$#" -eq 8 ] || usage
odin_phase=$1 odin_target=$2 odin_bank_id=$3 odin_bundle=$4
odin_archive_sha=$5 odin_archive_bytes=$6 odin_contract=$7
odin_fixture=${8:-}
case "$odin_phase" in inspect|stage|activate) ;; *) usage ;; esac
[ "$odin_contract" = 'system-six-trees-v1' ] || fail 'unknown archive scope'
case "$odin_bank_id" in ''|*[!a-zA-Z0-9_-]*) fail 'invalid bank ID' ;; esac
case "$odin_archive_sha" in *[!a-f0-9]*) fail 'invalid archive digest' ;; esac
[ "${#odin_archive_sha}" -eq 64 ] || fail 'invalid archive digest length'
case "$odin_archive_bytes" in ''|*[!0-9]*) fail 'invalid archive size' ;; esac
[ "$odin_archive_bytes" -gt 0 ] || fail 'empty archive'
[ "$(id -u)" -eq 0 ] || fail 'numeric ownership restoration requires root'
[ -d "$odin_target" ] && [ ! -L "$odin_target" ] || fail 'target is not a real directory'
[ "$(readlink -f "$odin_target")" = "$odin_target" ] || fail 'noncanonical target'

if [ "$odin_fixture" = '--fixture' ]; then
  # The test mount is a private directory copy, with no physical block nodes.
  [ "$odin_target" = /fixture-target ] || fail 'fixture target must be /fixture-target'
  [ ! -e /dev/sda18 ] || fail 'fixture exposes a physical root device'
  [ -f "$odin_target/.odin-offline-recovery-fixture" ] || fail 'missing fixture designation'
  [ "$(cat "$odin_target/.odin-offline-recovery-fixture")" = "$odin_archive_sha" ] || fail 'wrong fixture archive'
elif [ -z "$odin_fixture" ]; then
  [ "$odin_target" = /mnt/portal-root ] || fail 'offline target must be /mnt/portal-root'
  odin_pid1=$(tr '\000' ' ' </proc/1/cmdline)
  case "$odin_pid1" in '/init '|'/bin/sh /init ') ;; *) fail 'PID1 is not the proven RAM init' ;; esac
  awk '{ for (i = 1; i <= NF; i++) if ($i == "rdinit=/init") found = 1 } END { exit !found }' /proc/cmdline || fail 'not the RAM recovery boot'
  [ "$(tr -d '\000' </sys/firmware/devicetree/base/model)" = 'AYN Odin 2 Portal' ] || fail 'wrong device'
  case "${ODIN_EXPECT_ROOT_UUID:-}" in ''|*[!a-fA-F0-9-]*) fail 'expected filesystem UUID is required' ;; esac
  [ "${#ODIN_EXPECT_ROOT_UUID}" -eq 36 ] || fail 'invalid expected filesystem UUID'
  [ "$(findfs "UUID=$ODIN_EXPECT_ROOT_UUID")" = /dev/sda18 ] || fail 'root filesystem UUID does not match the recovery record'
  awk -v target="$odin_target" '$1 == "/dev/sda18" && $2 == target && $3 == "ext4" { found = 1 } END { exit !found }' /proc/mounts || fail 'expected root partition is not mounted here'
  if [ "$odin_phase" != inspect ]; then
    awk -v target="$odin_target" '$2 == target && $4 ~ /(^|,)rw(,|$)/ { found = 1 } END { exit !found }' /proc/mounts || fail 'restoration requires an explicitly read-write mount'
  fi
  # A second mount of this root could let a running system modify the files.
  [ "$(awk '$1 == "/dev/sda18" { count++ } END { print count+0 }' /proc/mounts)" -eq 1 ] || fail 'root partition is also mounted elsewhere'
else
  usage
fi

# Refuse submounts and symlinked ancestors: neither HOME nor the ESP/recovery
# partition may become reachable through a restored system tree.
awk -v target="$odin_target/" 'index($2, target) == 1 { bad = 1 } END { exit bad }' /proc/mounts || fail 'target contains a submount'
for odin_parent in var var/cache var/cache/pacman; do
  [ -d "$odin_target/$odin_parent" ] && [ ! -L "$odin_target/$odin_parent" ] || fail "unsafe parent $odin_parent"
done
[ -d "$odin_bundle" ] && [ ! -L "$odin_bundle" ] || fail 'missing portable tar bundle'
[ "$(readlink -f "$odin_bundle")" = "$odin_bundle" ] || fail 'noncanonical tool bundle'
case "$odin_bundle/" in "$odin_target/"*) fail 'tools must be independent of the installed root' ;; esac
[ -x "$odin_bundle/run-tar" ] || fail 'missing portable tar launcher'
(
  cd "$odin_bundle"
  sha256sum -c >/dev/null <<'SHA'
6de44f7be8296c8f17b4ff0e7f615a20fc2ca0104bc274c212eb844649a83f5b  bin/tar
b1f2738bdb51e6419d7062f96c8a44bd68853698dc5ac624fa6ca9f9b03d456d  lib/ld-linux-aarch64.so.1
976ae00af71340cf57b1502f45a657897dd5f8951b7ed1a18ecbf9739f751866  lib/libacl.so.1
6ab264fb4e8df9942b0fb75b48fcd5c30b2f081d8dfaa6c25d7be1d3fce5b2ab  lib/libc.so.6
ae76979a528508fb8ce05ee8f00a35dce2d8a6c60b33e2e7b01934bc18135bdc  run-tar
SHA
) || fail 'portable GNU tar bundle digest mismatch'
"$odin_bundle/run-tar" --version >/dev/null || fail 'portable GNU tar cannot run'
odin_bank="$odin_target/.odin-offline-recovery-$odin_bank_id"
[ ! -L "$odin_bank" ] || fail 'bank is a symlink'

if [ "$odin_phase" = inspect ] || [ "$odin_phase" = stage ]; then
  for odin_tree in usr etc opt root var/lib var/cache/pacman/pkg; do
    [ -d "$odin_target/$odin_tree" ] && [ ! -L "$odin_target/$odin_tree" ] || fail "unsafe or absent system tree $odin_tree"
  done
  [ ! -e "$odin_bank" ] || fail 'bank already exists; inspect its journal before proceeding'
fi
if [ "$odin_phase" = inspect ]; then
  echo 'Offline target guards pass. No system files changed. Verify archive/tool digests and sufficient free space before stage.'
  exit 0
fi

odin_scope='usr etc opt root var/lib var/cache/pacman/pkg'
if [ "$odin_phase" = stage ]; then
  # All failure-prone archive I/O occurs before active system paths are moved.
  odin_available_k=$(df -Pk "$odin_target" | awk 'NR == 2 { print $4 }')
  case "$odin_available_k" in ''|*[!0-9]*) fail 'cannot establish free staging space' ;; esac
  odin_required_k=$((odin_archive_bytes / 1024 * 3 + 1048576))
  [ "$odin_available_k" -ge "$odin_required_k" ] || fail 'insufficient space for archive, extracted trees and recovery margin'
  mkdir -m 700 "$odin_bank"
  printf '%s\n%s\n%s\n' "$odin_archive_sha" "$odin_archive_bytes" "$odin_contract" >"$odin_bank/contract"
  cat >"$odin_bank/system.tar"
  [ "$(wc -c <"$odin_bank/system.tar")" -eq "$odin_archive_bytes" ] || fail 'incomplete archive; active system unchanged'
  odin_actual=$(sha256sum "$odin_bank/system.tar")
  [ "${odin_actual%% *}" = "$odin_archive_sha" ] || fail 'archive digest mismatch; active system unchanged'
  "$odin_bundle/run-tar" -tf "$odin_bank/system.tar" >"$odin_bank/members" 2>"$odin_bank/list.stderr" || fail 'archive headers invalid'
  awk '
    /^\// || /(^|\/)\.\.(\/|$)/ { bad = 1 }
    ! /^(usr|etc|opt|root)(\/|$)/ && ! /^var\/lib(\/|$)/ && ! /^var\/cache\/pacman\/pkg(\/|$)/ { bad = 1 }
    END { exit bad }
  ' "$odin_bank/members" || fail 'archive contains a path outside the system scope'
  mkdir -m 700 "$odin_bank/staged" "$odin_bank/old"
  "$odin_bundle/run-tar" --acls --xattrs --xattrs-include='*' --numeric-owner -xpf "$odin_bank/system.tar" -C "$odin_bank/staged" 2>"$odin_bank/extract.stderr" || fail 'archive extraction failed; active system unchanged'
  for odin_tree in $odin_scope; do
    [ -d "$odin_bank/staged/$odin_tree" ] && [ ! -L "$odin_bank/staged/$odin_tree" ] || fail "archive lacks real directory $odin_tree"
  done
  for odin_parent in var var/cache var/cache/pacman; do
    [ -d "$odin_bank/staged/$odin_parent" ] && [ ! -L "$odin_bank/staged/$odin_parent" ] || fail 'unsafe staged ancestor'
  done
  "$odin_bundle/run-tar" --acls --xattrs --xattrs-include='*' --numeric-owner -df "$odin_bank/system.tar" -C "$odin_bank/staged" >"$odin_bank/compare.stdout" 2>"$odin_bank/compare.stderr" || fail 'restored files differ from archive; active system unchanged'
  printf '%s\n' "$odin_archive_sha" >"$odin_bank/READY"
  sync
  echo 'Recovery archive staged and compared. Active system paths and HOME are unchanged. Activation is a separate command.'
  exit 0
fi

[ -d "$odin_bank" ] && [ ! -L "$odin_bank" ] || fail 'missing recovery bank'
[ -f "$odin_bank/READY" ] && [ ! -L "$odin_bank/READY" ] || fail 'archive stage is not ready'
[ "$(cat "$odin_bank/READY")" = "$odin_archive_sha" ] || fail 'wrong staged archive'
[ "$(cat "$odin_bank/contract")" = "$(printf '%s\n%s\n%s' "$odin_archive_sha" "$odin_archive_bytes" "$odin_contract")" ] || fail 'archive contract changed'
[ ! -e "$odin_bank/ACTIVATED" ] || fail 'already activated; refusing to overwrite later changes'
[ -d "$odin_bank/old" ] && [ ! -L "$odin_bank/old" ] || fail 'unsafe old-system bank'
[ -d "$odin_bank/staged" ] && [ ! -L "$odin_bank/staged" ] || fail 'unsafe staged system'
mkdir "$odin_bank/activation.lock" 2>/dev/null || fail 'activation lock exists; inspect the process and journal before recovery'
trap 'rmdir "$odin_bank/activation.lock"' 0
trap 'exit 1' 1 2 15
if [ ! -e "$odin_bank/journal" ]; then
  odin_actual=$(sha256sum "$odin_bank/system.tar")
  [ "${odin_actual%% *}" = "$odin_archive_sha" ] || fail 'staged archive changed'
  "$odin_bundle/run-tar" --acls --xattrs --xattrs-include='*' --numeric-owner -df "$odin_bank/system.tar" -C "$odin_bank/staged" >"$odin_bank/activate-compare.stdout" 2>"$odin_bank/activate-compare.stderr" || fail 'staged files changed; active system unchanged'
fi

# Validate every move before the first move. A completed move is recognized on
# retry; an interrupted pair resumes from the saved old directory, not an overlay.
for odin_tree in $odin_scope; do
  odin_old="$odin_bank/old/$odin_tree"
  odin_new="$odin_bank/staged/$odin_tree"
  odin_live="$odin_target/$odin_tree"
  [ ! -L "$odin_old" ] && [ ! -L "$odin_new" ] && [ ! -L "$odin_live" ] || fail "symlink in swap $odin_tree"
  if [ -d "$odin_old" ]; then
    if [ -d "$odin_new" ]; then
      [ ! -e "$odin_live" ] || fail "ambiguous interrupted swap $odin_tree"
    else
      [ -d "$odin_live" ] || fail "missing restored tree $odin_tree"
    fi
  else
    [ -d "$odin_live" ] && [ -d "$odin_new" ] || fail "missing swap input $odin_tree"
  fi
done
for odin_tree in $odin_scope; do
  odin_old="$odin_bank/old/$odin_tree"
  odin_new="$odin_bank/staged/$odin_tree"
  odin_live="$odin_target/$odin_tree"
  printf '%s\n' "swapping $odin_tree" >>"$odin_bank/journal"
  if [ ! -d "$odin_old" ]; then
    mkdir -p "$(dirname "$odin_old")"
    mv "$odin_live" "$odin_old"
  fi
  if [ -d "$odin_new" ]; then mv "$odin_new" "$odin_live"; fi
  printf '%s\n' "restored $odin_tree" >>"$odin_bank/journal"
  sync
done
printf '%s\n' "$odin_archive_sha" >"$odin_bank/ACTIVATED"
sync
echo 'Six system trees restored. Prior trees retained in the recovery bank. HOME, boot and recovery were not restored. Verify before reboot.'
