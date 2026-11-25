# Updates and packages

Read this before any `pacman`, `yay` or `omarchy pkg` call and before any
system update.

## What is blocked, and by what

| Guard | Location | Effect |
| --- | --- | --- |
| Command wrapper | `/usr/local/bin/omarchy`, `omarchy-update`, `omarchy-migrate` | `omarchy update`, `omarchy up`, `omarchy migrate` and the two direct commands print a notice and exit 1. Other `omarchy` subcommands pass through to `/usr/bin/omarchy` |
| pacman hook | `/etc/pacman.d/hooks/00-odin-portal-transaction.hook`, running `/usr/local/lib/odin-portal-update/transaction-guard.py` | Aborts before the transaction unless a root-only one-use permit matches the pacman process, its exact archive arguments and their SHA256 |

The hook covers install, upgrade and removal of: `omarchy*`, `hyprland`,
`quickshell`, `qt6-*`, `systemd*`, `linux*`, `mkinitcpio*`, `snapper`,
`limine*`, `plymouth`, `sddm`.

Do not remove, edit, mask or work around either guard. Do not call
`/usr/bin/omarchy update` directly, and do not pass `--hookdir` or
`--dbpath` to pacman to avoid the hook. If a guard stops you, that is the
answer: tell the person which package triggered it.

## What an agent may do

- Install or remove an application package that the hook does not cover, when
  the person asked for it: `omarchy pkg add <pkg>` or `pacman -S <pkg>`.
  pacman lists every package in the transaction before it asks. Read that
  list. If it contains a covered package as a dependency upgrade, answer no.
- If a download fails with 404 because the local sync database is older than
  the mirror, stop and tell the person. Do not run `pacman -Sy`. Refreshing
  the database and then installing one package upgrades its dependencies
  without the rest of the system.
- AUR packages build on the device for ARM64. Many AUR packages are x86-64
  only. Check the `arch` line of the PKGBUILD first.

## A system update

A system update is a reviewed transaction. It needs the person's go-ahead, a
fresh backup and the launcher from the project repository
(`native/portal-update/apply-update.py`, with the procedure in
`native/portal-update/README.md`). The skill does not carry the launcher. In
outline:

1. A new root-private bank `/var/lib/odin-portal-update/<UTC stamp>/` holds
   `baseline.txt` (the exact `pacman -Q` output), `plan.json` (path and SHA256
   of every archive, each with its `.sig`, the archive count, and one reviewed
   answer per pacman prompt), and `backups.sha256`.
2. The archives are downloaded against a staging database under
   `/var/cache/odin-portal-update/<stamp>/db`, never the system database.
3. The launcher runs in a `systemd-run` unit with `/boot`, `/recovery` and
   `/home` read-only and device access closed. It installs with `pacman -U`
   and the exact archives.
4. A prompt beyond the reviewed answers reads end of file. pacman takes that
   as "no" and installs nothing.
5. New Omarchy migrations stay held. Each one is reviewed and only reviewed
   transforms are applied. No bulk migration and no update hooks are run.

The last bank on the reference unit is
`/var/lib/odin-portal-update/20261122T083518Z/`. The audit of the original
adoption is `/usr/local/share/odin-portal-update/audit.json`.

## Mesa and Steam

A host `mesa` update must be followed by the same Mesa release in the Steam
guest tree before any translated game starts. A 26.3.1 host with a 26.2.4
guest hung the GPU on every launch on 2026-11-22.
`/usr/local/libexec/odin-steam-guest-mesa-check` compares the two, and the
Steam launcher refuses to start on a mismatch. `portal-state` reports its
result.

## Apps outside pacman

Some desktop apps and agent CLIs on the reference unit were unpacked by hand
on 2026-10-13, before ARM64 packages existed. pacman does not update them.
`portal-state` lists them as "apps outside pacman" and "pinned agent CLIs".

- Apps: `~/.local/share/odin-apps/<name>/<version>/`, each started by a
  wrapper `~/.local/bin/<name>` with the version in its path.
- Agent CLIs: `~/.local/share/odin-harnesses/` holds a fixed OpenCode and Pi
  with update checks disabled. mise also declares both, and its shims come
  before `~/.local/bin` on a login `PATH`. Calling a mise shim for a tool that
  is not installed downloads it. Check with `type -a <command>` before running
  an agent CLI for the first time.
- `~/.local/bin/mise` and `~/.local/bin/yay` are copied binaries, not packages.

Most of these apps now have a package in the `omarchy` repository. Moving one
to its package is a package install: ask first, check that the app starts and
keeps its profile, and only then remove the old directory, its wrapper and its
launcher entry. Do not delete a directory under `odin-apps` to save space
without that check. `ollama-models` holds model data and stays.

## Voxtype

`voxtype-bin` comes from the `omarchy` repository and is not covered by the
hook. It still counts as a package update: ask first. After an update, check
that `/usr/bin/voxtype` links to `/usr/lib/voxtype/voxtype-onnx` and that the
daemon logs `Parakeet Tdt model loaded`.

## First-run notices repeating at login

With `omarchy-migrate-notify.service` or `omarchy-sleep-lock.service` masked,
`omarchy-provision-first-run` reruns at every login and repeats the welcome,
keybinding and Wi-Fi notices. Once the other steps in
`~/.local/state/omarchy/first-run.log` show "Completed", run
`omarchy-done mark first-run-user` once as the desktop user. Do not unmask
the units to stop the notices.
