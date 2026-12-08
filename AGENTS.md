# Working on the Odin 2 Portal port

Rules for AI coding agents and human contributors working in this repository.
Maintainer-specific notes (device access, deploy state), if present, are in the
git-ignored `AGENTS.local.md` beside this file. Read it after this one.

## Start

1. Read [README.md](README.md) for the install flow and release status, and
   [docs/hardware.md](docs/hardware.md) for what is accepted on hardware.
2. Read [docs/repositories.md](docs/repositories.md) before working across this
   repository, the controller fork or other owning projects.
3. Check `git status` and recent commits. Preserve existing work.
4. To repeat the installation on another Portal, follow
   [docs/reproducing.md](docs/reproducing.md).

## Device safety

- Changes to the Portal need the device owner's go-ahead for that action: no
  reboot, flash, restore, factory reset, package update or boot change
  without it.
- Read [docs/backup.md](docs/backup.md) and
  [docs/boot-recovery.md](docs/boot-recovery.md) before any boot, kernel, DTB
  or storage write.
- `native/one-time/` holds destructive scripts that were applied once during
  the original install. They are not routine setup.
- Do not run the stock Omarchy updater on the Portal. See
  [native/portal-update/README.md](native/portal-update/README.md).
- Deploy pattern: compare installed hashes with the repository, back up the
  affected files under `~/.local/state/<task>/<UTC stamp>/`, stage and replace
  atomically, restart only the affected service, then read the state back.
- The Omarchy shell caches compiled QML per path. A changed plugin must be
  installed into a fresh directory, or a `keepLoaded` plugin toggled out of and
  back into `/plugins` in `~/.config/omarchy/shell.json`.
- Preserve the user's newer settings on the device (modes, bindings, theme,
  hardware choices). Never replay an old snapshot over them.

## Testing on a desktop

- No live uinput, gamepad or keyboard-injection tests on an interactive
  desktop. A dry-run flag does not isolate virtual input from running
  applications.
- No ALSA or PipeWire runtime tests on a desktop that is in use.
- Run inspected, mocked tests by name instead of full discovery under
  `native/controls/`. Tests that need `evdev` can run with an inert stub on
  `PYTHONPATH`.
- Microphone tests need the person present with visible recording feedback.
- Record physical observations separately from enumeration, fixtures and
  synthetic tests. Never report acceptance a record does not show.

## Project rules

- Credit supporting projects in [CREDITS.md](CREDITS.md) and pin inspected
  revisions in [sources.json](sources.json) when adopting work. Keep upstream
  copyright and license notices, and list non-MIT files in [LICENSE](LICENSE).
- Use user-owned Omarchy configuration and plugin paths. `/usr/share/omarchy/`
  is package-owned.
- Keep device images, dumps, raw captures, logs with account data, keys and
  Bluetooth pairing keys out of Git. A factory reset does not make an image
  safe to share. `scripts/audit-public-tree.py` runs as the pre-commit hook.
  Never bypass it.
- Upstream contributions are tracked in
  [docs/upstream-prs/README.md](docs/upstream-prs/README.md). Recheck the
  upstream branch and open PRs before preparing one.

## Directory map

- `native/`: Portal installers, services, rules and integration code.
  `native/controls/` is the controls broker, `native/ui/` the odin-ui plugin,
  `native/touch/` the desktop touch plugin, `native/portal-update/` the update
  guard, `native/sleep/` the mainline sleep hooks, `native/kernel/` the
  mainline kernel config, udev rules, and build docs, `native/inference/` the
  native `llama-server` router, zram swap service, and telemetry HUD,
  `native/boot-splash/` the Plymouth boot splash (not working, not installed),
  and `native/skill/` the `this-device` agent skill for agents running on the
  Portal.
- `scripts/`, `bootstrap/`: inspection, capture, verification, boot-image
  builders, the RAM installer and repository audits.
- `native/one-time/`: destructive install-time scripts kept for reference.
- `plugins/controller-control/`: the Controller Control fork as a submodule.
- `docs/`: current documentation. `docs/upstream-prs/`: the contribution
  catalog.
