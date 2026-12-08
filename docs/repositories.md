# Repository map

This page lists the repositories related to the AYN Odin 2 Portal port: what
each owns and how it relates to this repository. Commit hashes are dated
observations. Refresh them before relying on them.

Related pages:

- [repository-workflow.md](repository-workflow.md): fetch, refresh and
  integration rules for contribution branches.
- [repository-ownership.json](repository-ownership.json): owner of every
  tracked source path.
- [upstream-prs/README.md](upstream-prs/README.md): the contribution catalog.
- [sources.json](../sources.json) and [CREDITS.md](../CREDITS.md): pinned
  sources and credits.

## Portal project

| Repository | Role |
| --- | --- |
| `TechLuddite/omarchy-odin2-portal` (this repository) | Project home: Portal adapters, installation, recovery, deployment, source pins, acceptance records and credits. |
| `TechLuddite/Bugs` | AI-human status overlay and relay. Replaced the odin-ui status overlay on the Portal on 2026-11-10. |
| `TechLuddite/omarchy-mobile-odin2` | The earlier project repository. It is not public. |

## Omarchy core and packages

| Upstream | Fork | State |
| --- | --- | --- |
| `omacom/omarchy` | `TechLuddite/omarchy` | Local integration branch `portal-integration` at upstream `af101a6fa` (2026-11-22); reference Portal runs `omarchy-dev 4.6.0.r8961.ga31cf3f-1` (2026-12-06). |
| `omacom/omarchy-pkgs` | `TechLuddite/omarchy-pkgs` | Branch `portal-integration`: upstream `4ec454cb` merged with the Neovim contribution as `4e3aef82` (2026-11-08). Contribution branch `fix/nvim-repackage-build-tree` at `2f82c5c8`, upstream draft PR 2116 ([C026](upstream-prs/026-nvim-repackage-build-tree.md)). |
| `omacom/omarchy-local-ai` | `TechLuddite/omarchy-local-ai` | `master` mirrors upstream `7026cdfbdb21` (2026-12-08); `portal-integration` (`186af8d073f7`, fork PRs #1, #2, and #3) integrates Stage 1 and Stage 2; `feat/llamacpp-turnip-image` (`a10556d`) open upstream as [PR #232](https://github.com/omacom/omarchy-local-ai/pull/232) ([C040](upstream-prs/040-omarchy-local-ai-llamacpp-turnip-image.md)); `feat/qualcomm-turnip-runtime` (`e59bee7`) open upstream as [Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233) ([C037](upstream-prs/037-omarchy-local-ai-qualcomm-sm8550.md)). |

## Plugins and upstream forks

| Repository | Upstream | State |
| --- | --- | --- |
| `TechLuddite/omarchy-gamepad-mapping` (Controller Control fork) | `perminder-klair/omarchy-controller-control` | Submodule `plugins/controller-control`, pinned at `67c2aa53` on branch `portal/upstream-8e22bcb-adapter` (2026-11-08): upstream `master` `8e22bcb` plus the Portal adapter. It matches the plugin installed on the Portal since 2026-10-20. Controller PRs #2 to #11 are merged upstream, and the OS-mode documentation PR #15 is open ([C027](upstream-prs/027-controller-os-mode-grab-note.md)). |
| `TechLuddite/omarchy-mobile` | `SimonSchubert/omarchy-mobile` | Branch `fix/bluetooth-pairing-state` at `93a14a9`, Bluetooth PR #1 closed unmerged on 2026-11-29 ([C001](upstream-prs/001-bluetooth-bond-state.md)). |
| `TechLuddite/moarchy-keyboard` | `SimonSchubert/moarchy-keyboard` | Branch `fix/keep-input-out-of-logs` at `e782bcd`, PR #1 open against upstream `main` `1a4585d` ([C017](upstream-prs/017-keyboard-log-redaction.md)). |
| `TechLuddite/distribution` | `ROCKNIX/distribution` | Branch `fix/portal-internal-microphone` at `0933683`, microphone PR 3514 merged 2026-11-09 ([C008](upstream-prs/008-portal-microphone.md)). |
| `TechLuddite/odin2-portal-hardware` | none | Hardware plugin, published 2026-11-07 at `f4b92e9` (0.4.2) and deployed on the Portal. |
| `TechLuddite/luddite-voice-osd` | none | Voice OSD 0.1.1 at `c662faf`, deployed on the Portal. See [direct-dictation.md](direct-dictation.md). |
| `TechLuddite/mesa` | `mesa/mesa` on gitlab.freedesktop.org | Created 2026-11-22. `main` mirrors upstream at `ccce8028776`. Branch `portal/26.3.1-a740-eco-revert` at `0b4b65a092b`: `mesa-26.3.1` with one A740 register commit reverted ([C036](upstream-prs/036-mesa-a740-mixed-version-hang.md)). Not installed on the Portal. |

## Linux kernel fork

`TechLuddite/linux` tracks Linux mainline (`v7.4-rc4`, `b6a9fa34ce41`; earlier `v7.4-rc1`, `6628e7d4c6b2`).

| Branch | Content |
| --- | --- |
| `portal/v7.4-rc4-clean-q6apm-v8-fan` | Installed Portal kernel (since 2026-12-06, rebuilt with DMA-BUF heaps and 128 MiB CMA on 2026-12-07). `portal/v7.4-rc4-clean-q6apm-v8` plus the H8 Portal DTB fan detachment (`901f3ffb03ec`, reviewed in closed [fork PR #1](https://github.com/TechLuddite/linux/pull/1) so `44d4158f1758` stays pinned for rollback, [C038](upstream-prs/038-kernel-portal-fan-thermal-zones.md)). |
| `portal/v7.4-rc4-clean-q6apm-v8` | Previous Portal kernel (`44d4158f1758`, 2026-11-23). Mainline 7.4-rc4 plus draft drivers and two-patch q6apm fix. |
| `portal/v7.4-rc1-clean` | Earlier 7.4-rc1 Portal kernel. Mainline plus the draft drivers and fixes. Head `529a84ea8` includes the q6apm ack fix. |
| `portal/v7.4-rc1-q6apm-ack` | The first revision of the q6apm ack fix alone ([C034](upstream-prs/034-kernel-q6apm-dai-ack.md)). |
| `upstream/q6apm-dai-ack-v8-signed` | The q6apm fix as posted to the lists on 2026-11-20, two patches, head `a4bcae0a3` ([C034](upstream-prs/034-kernel-q6apm-dai-ack.md)). |
| `portal/v7.4-rc1` | Mainline plus the carried ROCKNIX drivers, kept for comparison. |
| `upstream/htr3212-v3` | LED driver draft, 7 patches ([C030](upstream-prs/030-kernel-htr3212-leds.md)). |
| `upstream/ayn-odin2-gamepad-v5` | Gamepad driver draft ([C031](upstream-prs/031-kernel-ayn-odin2-gamepad.md)). |

Earlier `-v1` and `-v2` draft branches are superseded. They stay because the
fork does not accept force pushes. Test results are in
[mainline-kernel.md](mainline-kernel.md).

## Related projects

| Repository | Relation |
| --- | --- |
| `TechLuddite/SeeFix` | Stream Deck and OBS prior art. See [prior-art.md](prior-art.md). |
| `TechLuddite/omarchy-fleet-pkgs` | Independent of this project. |

Upstream projects this port builds on (Omarchy, omarchy-mobile, ROCKNIX,
Pocknix, Armbian and others) are credited in [CREDITS.md](../CREDITS.md) and
compared in [prior-art.md](prior-art.md).

## Mirror check, 2026-11-12

Confirmed: the public fork mirror branches were fast-forwarded and read back as
Omarchy `quattro` `ac6cb9c71`, packages `master` `4641589d`, ROCKNIX `next`
`bb80e85f98` and Linux `master` `ee8389930`. The mobile `main` `08baab5`
and keyboard `main` `1a4585d` already match upstream.

The controller fork now defaults to `master` `8e22bcb`, matching upstream, as
approved by the maintainer. Its older `main` `ba34545` is preserved, one commit
ahead and 42 behind upstream. The default selection and both heads were read back.
The local Portal integration branches, contribution branches, installed-kernel
branch and submodule pin were preserved. Mirror synchronization does not deploy
source to the Portal.

The Portal checkout was clean before the catalog refresh. Bugs has uncommitted
work and was left untouched. Hardware plugin `main` is now `7bfeb21`, matching
its public branch. The detailed scoped check is in
`upstream-prs/upstream-review.json` under `readiness_refresh_20261112`.

## Private data

Device images, backups, raw captures, account data and keys are kept outside
every Git repository. `scripts/audit-public-tree.py` runs as the pre-commit hook
and rejects them. A fresh clone must install that hook itself.

## Adding a repository

For each new fork or owning repository, record its upstream, fork, branch,
purpose, license, provenance and tested revision here, in
[sources.json](../sources.json) and in [CREDITS.md](../CREDITS.md).
Follow [repository-workflow.md](repository-workflow.md) for branch bases and
refreshes.
