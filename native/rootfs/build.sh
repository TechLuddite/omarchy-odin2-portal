#!/bin/bash
# Build the Odin 2 Portal root filesystem from Omarchy's packages with
# Omarchy's image flow (docs/rootfs-builder.md).
#
# Usage: build.sh [options] OUT
#   OUT                  New or empty directory. Receives root/, the logs,
#                        rootfs.tar.zst, PROVENANCE.json and sync/.
#   --sync-dbs DIR       Use these repository databases (*.db, plus *.db.sig
#                        where present) instead of downloading current ones.
#                        A previous build's OUT/sync reproduces its package set.
#   --cache DIR          Package archive cache shared between builds
#                        (default OUT/cache).
#   --portal-files DIR   Copy DIR's tree into the image as root-owned files:
#                        kernel modules, firmware and ALSA UCM staged for the
#                        Portal. Each file's sha256 goes into PROVENANCE.json.
#   --remove OUT         Delete a previous build directory. Its files belong to
#                        subordinate user IDs, so this runs in the namespace.
#
# Runs as an ordinary user on an aarch64 Linux host, as Omarchy's own aarch64
# images are built. It needs a subordinate ID range in /etc/subuid and
# /etc/subgid and newuidmap. No root, container, loop device or emulation is
# used: pacman and the image's own scripts run in a user namespace that maps
# root to the caller and the image's system users to the subordinate range.
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo=$(cd -- "$here/../.." && pwd)
alarm_mirror='https://arm-mirror.omarchy.org/$arch/$repo'
# Omarchy channel the image installs from and the installed system follows.
omarchy_channel=edge
omarchy_server="https://pkgs.omarchy.org/$omarchy_channel/\$arch"
moarchy_server='https://github.com/SimonSchubert/moarchy/releases/download/repo'
keyrings=(archlinuxarm omarchy moarchy)

die() { echo "build.sh: $*" >&2; exit 1; }
log() { printf '[%(%H:%M:%S)T] %s\n' -1 "$*"; }

enter_namespace() {
  exec unshare --fork --pid --mount --map-auto --map-root-user --setuid 0 --setgid 0 \
    env ODIN_ROOTFS_NS=1 "$0" "$@"
}

check_host() {
  local tool
  for tool in unshare newuidmap chroot pacman pacman-key bsdtar zstd gpg python3 git; do
    command -v "$tool" >/dev/null || die "missing host tool: $tool"
  done
  grep -q "^$(id -un):" /etc/subuid && grep -q "^$(id -un):" /etc/subgid ||
    die "no subordinate ID range for $(id -un) in /etc/subuid and /etc/subgid"
  [[ $(uname -m) == aarch64 ]] ||
    die "build on an aarch64 host: under qemu user emulation ufw cannot reach netfilter (docs/rootfs-builder.md)"
}

if [[ ${1:-} == --remove ]]; then
  target=${2:?Usage: build.sh --remove OUT}
  [[ -f $target/.odin-rootfs-build ]] || die "$target is not a build directory"
  [[ -n ${ODIN_ROOTFS_NS:-} ]] || enter_namespace "$@"
  rm -rf -- "$target"
  exit 0
fi

sync_src="" cache="" portal_files="" out=""
while (($#)); do
  case $1 in
    --sync-dbs) sync_src=$(realpath -e -- "${2:?}"); shift 2 ;;
    --cache) cache=$(realpath -m -- "${2:?}"); shift 2 ;;
    --portal-files) portal_files=$(realpath -e -- "${2:?}"); shift 2 ;;
    -h | --help) sed -n '2,/^set -euo/{/^set/d;s/^# \{0,1\}//;p}' "$0"; exit 0 ;;
    -*) die "unknown option: $1" ;;
    *) [[ -z $out ]] || die "one OUT directory only"; out=$(realpath -m -- "$1"); shift ;;
  esac
done
[[ -n $out ]] || die "Usage: build.sh [--sync-dbs DIR] [--cache DIR] [--portal-files DIR] OUT"

if [[ -z ${ODIN_ROOTFS_NS:-} ]]; then
  check_host
  if [[ -e $out ]]; then
    [[ -d $out && -z $(ls -A "$out") ]] || die "$out exists and is not empty"
  fi
  mkdir -p "$out"
  : >"$out/.odin-rootfs-build"
  args=()
  [[ -z $sync_src ]] || args+=(--sync-dbs "$sync_src")
  [[ -z $cache ]] || args+=(--cache "$cache")
  [[ -z $portal_files ]] || args+=(--portal-files "$portal_files")
  enter_namespace "${args[@]}" "$out"
fi

# Inside the namespace from here on: uid 0 is the caller.
root=$out/root
work=$out/work
cache=${cache:-$out/cache}
gnupg=$work/gnupg
conf=$work/pacman.conf
dbpath=$root/var/lib/pacman
logs=$out/logs
mkdir -p "$root" "$work" "$gnupg" "$cache" "$logs" "$dbpath/sync" "$root/var/cache/pacman/pkg" "$root/var/log"
exec > >(tee -a "$logs/build.log") 2>&1

# gpg-agent puts its sockets in /run/user/<uid>/gnupg, or beside the keyring
# when that directory is missing, where the build path is too long for a
# socket. Give namespace root its own runtime directory.
mount -t tmpfs -o mode=0755 tmpfs /run/user
install -d -m 0700 /run/user/0

builder_commit=$(git -C "$repo" rev-parse HEAD)
builder_clean=yes
[[ -z $(git -C "$repo" status --porcelain) ]] || builder_clean=no
log "Builder $builder_commit (clean tree: $builder_clean), output $out"

write_conf() { # $1 = SigLevel
  cat >"$conf" <<EOF
[options]
Architecture = aarch64
SigLevel = $1
LocalFileSigLevel = Optional
ParallelDownloads = 5
DisableSandbox
HookDir = $root/etc/pacman.d/hooks/

[omarchy]
Server = $omarchy_server

[core]
Server = $alarm_mirror

[extra]
Server = $alarm_mirror

[alarm]
Server = $alarm_mirror

[moarchy]
Server = $moarchy_server
EOF
}

pac() {
  pacman --config "$conf" --root "$root" --dbpath "$dbpath" --cachedir "$cache" \
    --gpgdir "$gnupg" --logfile "$root/var/log/pacman.log" --noconfirm "$@"
}

# 1. Repository databases: pinned copies, or the current ones.
write_conf Never
if [[ -n $sync_src ]]; then
  log "Using pinned repository databases from $sync_src"
  cp -- "$sync_src"/*.db "$dbpath/sync/"
  cp -- "$sync_src"/*.db.sig "$dbpath/sync/" 2>/dev/null || true
else
  log "Downloading current repository databases"
  pac -Sy
fi

# 2. Trust: the keyring packages' master keys must equal native/rootfs/trusted-keys.
log "Checking keyring packages against native/rootfs/trusted-keys"
pac -Swdd archlinuxarm-keyring omarchy-keyring moarchy-keyring
rm -rf "$work/keyrings"
mkdir -p "$work/keyrings"
for name in "${keyrings[@]}"; do
  archive=$(ls -1 "$cache/$name-keyring-"*.pkg.tar.* | grep -v '\.sig$' | sort -V | tail -1)
  bsdtar -xf "$archive" -C "$work/keyrings" --strip-components 4 \
    "usr/share/pacman/keyrings/$name.gpg" "usr/share/pacman/keyrings/$name-trusted"
  bsdtar -xf "$archive" -C "$work/keyrings" --strip-components 4 \
    "usr/share/pacman/keyrings/$name-revoked" 2>/dev/null || true
  expected=$(awk -v k="$name" '$1==k {print $2}' "$here/trusted-keys" | sort)
  actual=$(cut -d: -f1 "$work/keyrings/$name-trusted" | sort)
  [[ -n $expected && $actual == "$expected" ]] ||
    die "$name keyring trusts [$actual], native/rootfs/trusted-keys pins [$expected]"
  while read -r fpr; do
    gpg --show-keys --with-colons "$work/keyrings/$name.gpg" 2>/dev/null |
      awk -F: '$1=="fpr" {print $10}' | grep -qx "$fpr" || die "$name.gpg lacks pinned key $fpr"
  done <<<"$expected"
done
rm -rf "$gnupg"
pacman-key --gpgdir "$gnupg" --init >/dev/null
pacman-key --gpgdir "$gnupg" --populate-from "$work/keyrings" --populate "${keyrings[@]}"

write_conf 'Required DatabaseOptional'
if [[ -n $sync_src ]]; then
  for sig in "$dbpath"/sync/*.db.sig; do
    [[ -e $sig ]] || continue
    pacman-key --gpgdir "$gnupg" --verify "$sig" "${sig%.sig}" || die "signature check failed: $sig"
  done
else
  log "Downloading the databases again with signature checks"
  pac -Syy
fi
mkdir -p "$out/sync"
cp -- "$dbpath"/sync/*.db "$out/sync/"
cp -- "$dbpath"/sync/*.db.sig "$out/sync/" 2>/dev/null || true

# 3. Chroot mounts for scriptlets, hooks and the image's own setup.
for dir in proc sys dev run tmp; do mkdir -p "$root/$dir"; done
mount -t proc proc "$root/proc"
mount --rbind /sys "$root/sys"
mount --rbind /dev "$root/dev"
mount -t tmpfs -o mode=0755 run "$root/run"
mount -t tmpfs -o mode=1777 tmp "$root/tmp"
# The /sys and /dev submounts come from the host and are locked in this
# namespace, so they cannot come off one by one. Detach each tree whole.
cleanup() {
  local dir
  for dir in tmp run dev sys proc; do umount -l "$root/$dir" 2>/dev/null || true; done
}
trap cleanup EXIT

# Each chroot command gets an empty network namespace of its own: Omarchy's
# firewall step adds ufw test rules there, never to the build host's firewall.
in_root() {
  unshare --net chroot "$root" /usr/bin/env -i HOME=/root TERM=dumb LANG=C.UTF-8 \
    PATH=/usr/local/sbin:/usr/local/bin:/usr/bin "$@"
}

# 4. Base system, then omarchy-settings alone so its platform guard is in place
#    before any platform package (upstream image contract, step 1).
log "Installing base"
pac -S base
log "Installing omarchy-settings-dev alone"
pac -S omarchy-settings-dev

# 5. Image-target manifest (step 2). The runtime defers hardware steps to the
#    device's first boot while it exists and ignores the extra keys.
install -d -m 0755 "$root/var/lib/omarchy/image"
manifest=$root/var/lib/omarchy/image/target
cat >"$manifest" <<EOF
format=1
platform=aarch64
image_profile=odin2-portal
builder_commit=$builder_commit
builder_tree_clean=$builder_clean
EOF
chmod 0644 "$manifest"

# 6. Runtime and the composed package set (step 3).
log "Composing the package set from the verified runtime archive"
# -Sw checks the archive's signature against the pinned keys before keeping it.
pac -Swdd omarchy-dev
runtime=$(ls -1 "$cache"/omarchy-dev-*.pkg.tar.zst | sort -V | tail -1)
rm -rf "$work/runtime"
mkdir -p "$work/runtime"
bsdtar -xf "$runtime" -C "$work/runtime"
bash "$here/compose-packages.sh" "$work/runtime/usr/share/omarchy" >"$out/requested-packages.txt"
log "Installing $(wc -l <"$out/requested-packages.txt") requested packages"
mapfile -t requested <"$out/requested-packages.txt"
pac -S --needed "${requested[@]}"

# 7. Omarchy's own system setup, deferring hardware and the owner (step 4).
# config/snapper.sh runs `snapper create-config /` only when no config exists.
# That command makes /.snapshots, which needs the mounted btrfs root, so the
# install step creates it instead. Seed the config with the same Omarchy
# template the step installs over it.
[[ -f $root/etc/snapper/configs/root ]] ||
  install -Dm644 "$root/usr/share/omarchy/default/snapper/root" "$root/etc/snapper/configs/root"
log "Running omarchy-apply-system --defer-provisioning --first-install"
# OMARCHY_MIRROR picks the channel post-install/pacman.sh writes into the
# image's pacman.conf. Unset, an aarch64 install falls back to stable.
if ! in_root OMARCHY_MIRROR=$omarchy_channel omarchy-apply-system --defer-provisioning --first-install 2>&1 | tee "$logs/apply-system.log"; then
  die "omarchy-apply-system failed; see $logs/apply-system.log and $root/var/log/omarchy-install.log"
fi

# First-boot owner form on tty1, armed the way omarchy-system-factory-reset arms it.
install -d -m 0755 "$root/var/lib/omarchy/provisioning"
: >"$root/var/lib/omarchy/provisioning/pending"
install -Dm644 "$root/usr/share/omarchy/install/provisioning/omarchy-provision-owner.service" \
  "$root/etc/systemd/system/omarchy-provision-owner.service"
install -d "$root/etc/systemd/system/multi-user.target.wants"
ln -sfn /etc/systemd/system/omarchy-provision-owner.service \
  "$root/etc/systemd/system/multi-user.target.wants/omarchy-provision-owner.service"

# 8. Portal additions (docs/rootfs-builder.md, "What stays Portal-specific").
log "Adding Portal files"
cp -r --no-preserve=ownership "$here/portal-root/." "$root/"
install -Dm755 "$repo/native/usb-gadget.sh" "$root/usr/local/sbin/omarchy-usb-gadget"
install -d -m 0700 "$root/recovery"
in_root systemctl enable omarchy-usb-gadget.service
# Sleep stays off until suspend passes hardware acceptance.
in_root systemctl mask suspend.target hibernate.target hybrid-sleep.target
# omarchy-apply-pacman wrote Omarchy's channel config. Simon's keyboard comes
# from the moarchy repository, so updates need it there too.
grep -q '^\[moarchy\]' "$root/etc/pacman.conf" ||
  printf '\n[moarchy]\nSigLevel = Required DatabaseOptional\nServer = %s\n' "$moarchy_server" >>"$root/etc/pacman.conf"
portal_hashes=$work/portal-files.sha256
: >"$portal_hashes"
if [[ -n $portal_files ]]; then
  log "Copying staged Portal files from $portal_files"
  cp -r --no-preserve=ownership "$portal_files/." "$root/"
  (cd "$portal_files" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) >"$portal_hashes"
fi

# 9. Finalize as omarchy-iso builder/build-root-image.sh does.
log "Finalizing"
gpgconf --homedir "$root/etc/pacman.d/gnupg" --kill all 2>/dev/null || true
rm -rf "$root/etc/pacman.d/gnupg"
: >"$root/etc/machine-id"
find "$root/var/log" -mindepth 1 ! -name pacman.log ! -name omarchy-install.log -delete
rm -rf "$root/var/cache/pacman/pkg"/*
[[ -L $root/etc/resolv.conf ]] || rm -f "$root/etc/resolv.conf"

built=$(date -u +%Y-%m-%dT%H:%M:%SZ)
package_set=$(python3 "$here/provenance.py" "$root" "$dbpath/sync" "$cache" "$out/PROVENANCE.json" \
  "builder_commit=$builder_commit" "builder_tree_clean=$builder_clean" "built=$built" \
  "portal_files=$(sha256sum "$portal_hashes" | cut -d' ' -f1)")
cp "$portal_hashes" "$out/portal-files.sha256"
printf 'package_set_sha256=%s\nbuilt=%s\n' "$package_set" "$built" >>"$manifest"
cp "$manifest" "$out/image-target"

cleanup
trap - EXIT
if findmnt -rno TARGET | grep -q "^$root/"; then
  die "mounts remain under $root: $(findmnt -rno TARGET | grep "^$root/" | tr '\n' ' ')"
fi

# 10. Archive with numeric owners, ACLs, extended attributes and file capabilities.
log "Writing rootfs.tar.zst"
bsdtar --one-file-system --numeric-owner --acls --xattrs -C "$root" -cf - . |
  zstd -T0 -10 -q -o "$out/rootfs.tar.zst" || die "writing rootfs.tar.zst failed"
(cd "$out" && sha256sum rootfs.tar.zst PROVENANCE.json requested-packages.txt image-target >SHA256SUMS)
log "Done: package set $package_set, $(jq -r '.packages | length' "$out/PROVENANCE.json" 2>/dev/null || echo '?') packages"
