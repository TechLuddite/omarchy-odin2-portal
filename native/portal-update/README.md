# Portal ARM package adoption

This integration is specific to the verified AYN Odin 2 Portal Btrfs/custom-boot
installation (migrated in place from ext4 on 2026-12-11). It is not the normal mobile installer or a general updater.
See execution/recovery evidence.

`adopt-system.py` consumes the root-private, freshly verified preflight bank.
It refuses a changed baseline, archive, unowned conflict, directory mode or
retired default. It preserves additional JetBrains faces, compatible qdisc and
accepted memory/network tuning before installing the pinned signed archives.
Only the reviewed font replacement and package confirmation receive affirmative
answers. Package files are never taken over with an overwrite glob.

The live transaction runs in a systemd unit with boot/recovery/kernel-module and
user HOME paths read-only, and physical device access denied. No kernel, firmware,
bootloader, slot, AVB or UCM migration is included. Custom input membership stays.
The separate config phase runs only the19 reviewed source-hash-pinned transforms
and the native Voxtype default adapter. It writes a Portal audit, not fabricated
stock migration completion markers.

The wrapper holds ordinary update/bulk-migrate entrypoints, and the pacman hook
protects the core desktop/boot integration packages. The hook requires a root-only
one-use permit tied to an actual pacman PID, exact archive arguments and SHA256s.
It is removed after the transaction. Other application-only package operations
are outside this hook unless they also change a protected integration package.
Stock migration invitation services are masked so they cannot offer bulk replay.

Omarchy's `default/hypr/envs.lua` puts `$OMARCHY_PATH/bin` first in `PATH` for
every process Hyprland starts, ahead of the wrappers in `/usr/local/bin`. The
directory `/usr/local/lib/odin-portal-update/guard-bin` holds links for
`omarchy`, `omarchy-update` and `omarchy-migrate` only, each to
`../omarchy-portal-command`. `odin-path.lua`, installed as
`~/.config/hypr/odin-path.lua` and loaded by a `require("hypr.odin-path")` line
at the end of `~/.config/hypr/hyprland.lua`, puts that directory first. Both
were installed by hand on the reference unit on 2026-11-26. `adopt-system.py`
does not create them yet.

Omarchy's first-run step treats a masked unit as a failure: with
`omarchy-migrate-notify.service` or `omarchy-sleep-lock.service` masked,
`omarchy-provision-first-run` reruns at every login and repeats the welcome,
keybinding and Wi-Fi notices. After the other steps in
`~/.local/state/omarchy/first-run.log` show "Completed", run
`omarchy-done mark first-run-user` once as the desktop user. Done on the
maintainer's Portal on 2026-11-22.
The original packaged scripts and historical migration files remain intact.

Root and user recovery archives, plus the refreshed system/user-config deltas,
are verified on both Portal and host. For failure recovery, RAM-boot the verified
image, authenticate its independently pinned SSH host key, identify the recorded
root UUID, then use `restore-system-offline.sh` inspect/stage/activate with the
recorded original raw-tar digest/size. Review the journal before resuming an
interrupted swap. Restore current technical config deltas from the host only
after confirming their scope and absence of newer user changes. Do not restore
HOME, personal Documents, game data, boot or recovery as part of a system-tree
rollback. Never use a source bank as a substitute for full-system recovery.


Live acceptance added explicit runtime/public-directory permission checks and
optional-service executable conditions. The observed `/run` mode is normalized
through `00-odin-runtime-directory.conf`. The signed settings cleanup was rerun
successfully after correction. Read the execution record for the initially
executed source versus these documented corrections; do not hide failed attempts.

## Routine reviewed updates

`apply-update.py` is the launcher for later updates.
`adopt-system.py` stays as the record of the one-time adoption and is pinned to
its 96 archives. It takes the bank and the rehearsal directory as arguments:
`adopt-system.py BANK REHEARSAL`. A routine update uses a new root-private bank
`/var/lib/odin-portal-update/<UTC timestamp>/` holding:

- `baseline.txt` and `plan.json`: the exact `pacman -Q` output, the absolute
  path and SHA256 of every archive under `packages/` (each with its `.sig`),
  `archive_count`, and `answers`, one reviewed answer per pacman prompt in order.
- `backups.sha256`: hashes of the system and user archives in the bank.

Prepare the archives without touching the system database: sync a staging
database under `/var/cache/odin-portal-update/<timestamp>/db` (mode 0755, with
`local` linked to `/var/lib/pacman/local` before the sync, so the `alpm`
download user can write), then `pacman -Swu --dbpath … --cachedir …` and copy
the archives into the bank. Run the launcher in a sandboxed unit:

```sh
systemd-run --unit=odin-portal-update --wait --collect \
  -p ReadOnlyPaths="/boot /recovery /home" -p ProtectKernelModules=yes \
  -p DevicePolicy=closed /usr/bin/python3 <bank>/apply-update.py <bank>
```

The transaction guard accepts only `-U` and the exact archives, so answers are
given on stdin. A prompt beyond `answers` reads EOF, which pacman treats as
"no", and the transaction stops with nothing installed. A used bank refuses a
second run. Move `STARTED` into an `attempt-N/` record only after `pacman -Q`
matches the baseline again. Migrations stay held: review each new one, and
apply only reviewed transforms. Run no update hooks or bulk migration.

A host `mesa` update must be followed by the same release in the Steam guest
tree before any translated game is launched. A 26.3.1 host with a 26.2.4 guest
hung the GPU on every launch on 2026-11-22. See
[docs/steam.md](../../docs/steam.md), "Keep guest and host Mesa on the same
release". After the transaction `apply-update.py` runs
`/usr/local/libexec/odin-steam-guest-mesa-check` when it is installed. On a
mismatch it prints the two releases and writes them to `guest-mesa-check` in
the bank, and the Steam launcher refuses to start until the guest is updated.
