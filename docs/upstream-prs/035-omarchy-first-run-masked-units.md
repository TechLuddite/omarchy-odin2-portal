# C035: Omarchy first-run repeats at every login when a user unit is masked

Target: [omacom/omarchy](https://github.com/omacom/omarchy).
Status: closed on 2026-11-23 as a duplicate of upstream PR 19545, which was
opened on 2026-11-20 by another contributor, makes the same fix through
`LoadState` and updates the first-run test. The Portal's log evidence was
posted there. The searches run before submission did not find it.
History: `submitted` as [PR 19944](https://github.com/omacom/omarchy/pull/19944) on 2026-11-23, with the maintainer's
approval. One commit, `c902c6500`, on the branch `fix/first-run-masked-units`
of `TechLuddite/omarchy`, based on `upstream/quattro` at `c79f6930f`. It
merged cleanly into `quattro` at `de35f241a` when submitted. The pull request
names upstream issue 12515 as related and not fixed. Agent-written text.

## Problem

`install/user/first-run/enable-user-units.sh` counts a failed
`systemctl --user enable` as a failed first-run step.
`omarchy-provision-first-run` then leaves `first-run-user` unmarked and runs
again at the next login. Enabling a masked unit always fails, so a user who
has masked any of the seven units gets the welcome, keybinding and Wi-Fi
notifications at every login, and the other first-run steps run again each
time.

The Portal masks `omarchy-sleep-lock.service` and
`omarchy-migrate-notify.service` on purpose. Its
`~/.local/state/omarchy/first-run.log` shows 175 runs of "Failed: enable user
systemd units (exit code: 1)" between 2026-10-12 and 2026-11-22.

## Change

The loop skips a unit that `systemctl --user is-enabled` reports as `masked`
or `masked-runtime`. A unit that is missing, or that fails to enable or start
for any other reason, still fails the step. One file, seven added lines.

## Verification, 2026-11-22

- The script against a stub `systemctl` that reports two of the seven units
  as masked and fails their `enable`: the upstream script exits 1, the patched
  script exits 0 with the five unmasked units enabled and started.
- `bash -n` passes on the changed file.
- Not tested: a fresh install, and the patched script in a real session.
- Three searches of omacom/omarchy found no matching issue or pull request.

## Portal workaround

`omarchy-done mark first-run-user` was run on the Portal on 2026-11-22, so
first-run no longer runs there. No first-run log lines appeared after the
next reboot. See
[native/portal-update/README.md](../../native/portal-update/README.md).

## Open

- The branch is not on `TechLuddite/omarchy`: the clone's push URL is set to
  `disabled`. The maintainer decides how it gets to the fork.
- Recheck `upstream/quattro` and open pull requests before submitting.
