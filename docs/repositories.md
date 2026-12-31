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
| `TechLuddite/omaboot` | Independent MIT-licensed Rust Linux DRM/KMS and `kexec` boot manager (public, `v0.1.0` at `e757e16` on 2026-12-15). Installed in `/boot/KERNEL` on the Portal on 2026-12-15 for on-device Btrfs Snapper snapshot selection (`overlayfs`), live `colors.toml` auto-theming, matching Plymouth theme and DRM handoff, alternate ESP kernel `kexec`, and USB RAM recovery. |
| `TechLuddite/Bugs` | AI-human status overlay and relay. Replaced the odin-ui status overlay on the Portal on 2026-11-10 (set to manual start on 2026-12-15). |
| `TechLuddite/Luddite-Voice-Router` | Independent Apache-2.0 LoRA dataset generator, training/eval harness, and benchmarks for [`TechLuddite/Luddite-Voice-Router-Granite-350M`](https://huggingface.co/TechLuddite/Luddite-Voice-Router-Granite-350M) (`26c4dee`, v3, derived from `ibm-granite/granite-4.0-350m`). Deployed on the Portal via `native/voice/odin-voice-router.service` (Adreno 740 Vulkan `Q8_0`). |
| `TechLuddite/omarchy-mobile-odin2` | The earlier project repository. It is not public. |

## Omarchy core and packages

| Upstream | Fork | State |
| --- | --- | --- |
| `omacom/omarchy` | `TechLuddite/omarchy` | `quattro` and local `portal-integration` synced to `4d9abe893` (upstream `quattro` checked at `004bdadef` on 2026-12-29). Open upstream PRs: `fix/powerprofiles-ignore-placeholder` (`16d96dd31`, [PR #24739](https://github.com/omacom/omarchy/pull/24739), `MERGEABLE`, `omarchybot` **Recommend: Merge**, [C043](upstream-prs/043-omarchy-powerprofiles-placeholder.md)), `feat/voice-stt-endpoint` (rebased onto Omi `004bdadef` at `a2dcec0a9` on 2026-12-29, [PR #24949](https://github.com/omacom/omarchy/pull/24949), `MERGEABLE`, 6/6 CI green, Greptile `5/5`, [C044](upstream-prs/044-omarchy-voice-stt-endpoint.md)), and `fix/omi-speech-hybrid-cores` (`389b1dc5c`, [PR #25664](https://github.com/omacom/omarchy/pull/25664), [C046](upstream-prs/046-omarchy-omi-speech-hybrid-cores.md)). Fork branch `portal/omi-voice-stack` (`1cd37cdfc`, rebased warm session-scoped Claude Code + Pocket-TTS worker scheduling on top of `faa4f7e04`) is deployed in the Portal's user voice overlay (`~/.local/share/omarchy-voice-omi/`), while `feat/voice-warm-claude-session` (`c937ca745`) stays held on the fork pending multi-harness generalization. Reference Portal runs `omarchy-dev 4.6.0.r9959.g004bdad-1` (2026-12-29, Omi). |
| `omacom/omarchy-pkgs` | `TechLuddite/omarchy-pkgs` | `master` last synced to `56e8e4f7` (2026-12-21; upstream `master` at `dba5718a514a` on 2026-12-23). Local `portal-integration` remains at `4e3aef82`. Contribution branch `fix/nvim-repackage-build-tree` is open as [PR #2116](https://github.com/omacom/omarchy-pkgs/pull/2116) (rebased to `51f9a405` on 2026-12-11, `MERGEABLE`, [C026](upstream-prs/026-nvim-repackage-build-tree.md)). [Issue #5465](https://github.com/omacom/omarchy-pkgs/issues/5465) reports 24 verified MIT license install gaps (`omarchybot` confirmed 2026-12-25, [C023](upstream-prs/023-package-license-files.md)). |
| `omacom/omarchy-local-ai` | `TechLuddite/omarchy-local-ai` | `master` last synced to `4325c69` (2026-12-21; upstream `master` at `44cb429c088c` on 2026-12-23). `portal-integration` (`186af8d073f7`, fork PRs #1, #2, and #3) integrates Stage 1 and Stage 2. Upstream [PR #232](https://github.com/omacom/omarchy-local-ai/pull/232) ([C040](upstream-prs/040-omarchy-local-ai-llamacpp-turnip-image.md)) and [Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233) ([C037](upstream-prs/037-omarchy-local-ai-qualcomm-sm8550.md)) were closed unmerged by `dhh` on `2026-12-24T05:22Z` pending Snapdragon X2 Elite laptop `tools/bench` results and an explicit Mesa version pin. |

## Plugins and upstream forks

| Repository | Upstream | State |
| --- | --- | --- |
| `TechLuddite/omarchy-gamepad-mapping` (Controller Control fork) | `perminder-klair/omarchy-controller-control` | Submodule `plugins/controller-control`, pinned at `67c2aa53` on branch `portal/upstream-8e22bcb-adapter` (2026-11-08): upstream `master` `8e22bcb` plus the Portal adapter. It matches the plugin installed on the Portal since 2026-10-20. Controller PRs #2 to #11 are merged upstream, and the OS-mode documentation PR #15 is open ([C027](upstream-prs/027-controller-os-mode-grab-note.md)). |
| `TechLuddite/omarchy-mobile` | `SimonSchubert/omarchy-mobile` | Fork returns HTTP 404 on GitHub (checked 2026-12-08); Bluetooth PR #1 closed unmerged on 2026-11-29 ([C001](upstream-prs/001-bluetooth-bond-state.md)). Upstream `main` moved to `f371583166` (narrow-screen screenshots for upstream `omacom/omarchy` PRs). |
| `TechLuddite/moarchy-keyboard` | `SimonSchubert/moarchy-keyboard` | Branch `fix/keep-input-out-of-logs` at `e782bcd`, PR #1 open against upstream `main` `1a4585d` ([C017](upstream-prs/017-keyboard-log-redaction.md)). |
| `TechLuddite/distribution` | `ROCKNIX/distribution` | `next` fast-forwarded to upstream `38d6803dc7` (2026-12-21). Branch `fix/portal-internal-microphone` at `0933683`, microphone PR 3514 merged 2026-11-09 ([C008](upstream-prs/008-portal-microphone.md)). |
| `TechLuddite/odin2-portal-hardware` | none | Hardware plugin `main` at `1d2eaea` (0.5.0 + PR #3 NPU HUD/2-tab popup/Cockpit overhaul, PR #4 manual and event-driven auto screen rotation, and PR #5 removing the popping 85°C thermal warning banner, 2026-12-11), deployed on the Portal in `io.github.techluddite.odin2-portal-hardware.local-0.5.0-20261211f`. |
| `TechLuddite/luddite-voice-osd` | none | Voice OSD `main` at `6eeeac5a1e8e` (2026-11-27, README retirement notice). See [direct-dictation.md](direct-dictation.md). |
| `TechLuddite/voxtype` | `peteonrails/voxtype` | `dev` fast-forwarded to upstream `00e4b50a` (`v1.4.1`, 2026-12-26), which includes in-process `native-engine` (`voxasr`), `#1188` (`transcribe.cpp 0.5.2`), `#1149` (shipped `luddite` Quickshell OSD style), `#1228` (clean EOF worker shutdown via `#1253`), and the `VOXTYPE_RUNTIME=legacy` escape hatch for `voxtype-gguf-worker`. `feat/hexagon-npu-upstream` (`215d732f`, signed) remains open upstream as [Draft PR #1250](https://github.com/peteonrails/voxtype/pull/1250), `feat/aarch64-vulkan-gguf-worker` (`f2868c8c`, signed) stays staged locally, and Fork Draft PR #1 (`feat/hexagon-npu`, `4a0acd36`) stays preserved while NPU porting to `voxasr` is paused ([C042](upstream-prs/042-voxtype-aarch64-vulkan-and-hexagon.md)). |
| `TechLuddite/llama.cpp` | `ggml-org/llama.cpp` | Created 2026-12-26. `master` mirrors upstream (`5ddea817b`). `portal-integration` merges `feat/hexagon-pad-reflect-conv-transpose-1d` (`26d603b2b`, [fork PR #1](https://github.com/TechLuddite/llama.cpp/pull/1)), open upstream as [ggml-org/llama.cpp#36003](https://github.com/ggml-org/llama.cpp/pull/36003) ([C045](upstream-prs/045-llamacpp-hexagon-pad-reflect-conv-transpose-1d.md)). `portal/kokoro-hexagon-0split` holds the 4-op (`SIN`/`COS`/`PAD_REFLECT_1D`/`CONV_TRANSPOSE_1D`) Portal Kokoro-82M `HTP0` build deployed in `odin-kokoro-hexagon.service`. |
| `TechLuddite/mesa` | `mesa/mesa` on gitlab.freedesktop.org | Created 2026-11-22. `main` fast-forwarded to upstream `3b63fbe00ec` (2026-12-21). Branch `portal/26.3.1-a740-eco-revert` at `0b4b65a092b`: `mesa-26.3.1` with one A740 register commit reverted ([C036](upstream-prs/036-mesa-a740-mixed-version-hang.md)). Not installed on the Portal. |
| `TechLuddite/steam-runtime-tools` | `steamrt/steam-runtime-tools` on gitlab.steamos.cloud | Created 2026-12-30. `main` mirrors upstream `v0.20261208.0` (`3d11181`). DCO signed-off branch `fix/skip-trivial-provider-locales` (`4a48010a`) skips `C`/`POSIX`-only provider `lib/locale` dirs, submitted via [ValveSoftware/steam-runtime#889](https://github.com/ValveSoftware/steam-runtime/issues/889) ([C048](upstream-prs/048-steam-runtime-tools-trivial-provider-locales.md)). Not installed over Steam's managed `SteamLinuxRuntime_4`. |
| `TechLuddite/FEX` | `FEX-Emu/FEX` | Created 2026-12-30. `FEX-Emu/FEX` `CONTRIBUTING.md` prohibits AI/LLM code contributions (`#6278` closed immediately upon policy check); both bugs were reported cleanly as issue-only reports: `fix/fexserver-detach-stdio` (`fcd4172`, `2,019 -> 18.5 ms` on captured `--wait_pipe`, kept on fork only, [FEX-Emu/FEX#6280](https://github.com/FEX-Emu/FEX/issues/6280), [C049](upstream-prs/049-fex-fexserver-detach-stdio.md)) and `fix/suspend-all-threads-ntstatus` (`42bb339`, cross-compiled `libwow64fex.dll`/`libarm64ecfex.dll` deployed locally into Portal `Proton Experimental (ARM64)` fixing DiRT 3 exit hang, [FEX-Emu/FEX#6281](https://github.com/FEX-Emu/FEX/issues/6281), [C051](upstream-prs/051-fex-btcpuprocessterm-suspend-hang.md)). |

## Linux kernel fork

`TechLuddite/linux` `master` mirrors Linux mainline (`a79543c10b20`, 2026-12-25; `v7.4` tagged; installed Portal kernel tracks `v7.4-rc4`, `b6a9fa34ce41`).

| Branch | Content |
| --- | --- |
| `portal/v7.4-rc4-clean-q6apm-v8-fan` | Installed Portal kernel (since 2026-12-06, rebuilt with DMA-BUF heaps and 128 MiB CMA on 2026-12-07). `portal/v7.4-rc4-clean-q6apm-v8` plus the H8 Portal DTB fan detachment (`901f3ffb03ec`, reviewed in closed [fork PR #1](https://github.com/TechLuddite/linux/pull/1) so `44d4158f1758` stays pinned for rollback, [C038](upstream-prs/038-kernel-portal-fan-thermal-zones.md)). |
| `portal/v7.4-rc4-clean-q6apm-v8` | Previous Portal kernel (`44d4158f1758`, 2026-11-23). Mainline 7.4-rc4 plus draft drivers and two-patch q6apm fix. |
| `portal/v7.4-rc1-clean` | Earlier 7.4-rc1 Portal kernel. Mainline plus the draft drivers and fixes. Head `529a84ea8` includes the q6apm ack fix. |
| `portal/v7.4-rc1-q6apm-ack` | The first revision of the q6apm ack fix alone ([C034](upstream-prs/034-kernel-q6apm-dai-ack.md)). |
| `upstream/q6apm-dai-ack-v8-signed` | The q6apm fix posted 2026-11-20, head `a4bcae0a3`, **merged in mainline Linux** (`a81d29df131f`, `164041af6c`, merge `0fe506c81cc4`, [C034](upstream-prs/034-kernel-q6apm-dai-ack.md)). |
| `upstream/portal-touch-orientation-v3-signed` | Portal touchscreen pre-rotation fix posted 2026-12-25 (`95bed82c618c` on `v7.4`, `Cc: stable`, [C032](upstream-prs/032-kernel-portal-touch-orientation.md)). |
| `upstream/ayntec-gpuss-cooling-map-v1-signed` | Mainline `qcs8550-ayntec-common.dtsi` `gpuss-0-thermal` GPU cooling-map fix posted 2026-12-25 (`70bb5b44c60a` on `v7.4`, `Cc: stable`, [C038](upstream-prs/038-kernel-portal-fan-thermal-zones.md)). |
| `upstream/input-async-rcu-detach` | Local 4-patch `linux-input` async RCU detach series (`653405113520` on `v7.5-rc1` `f69035c81d74`), signed & posted to `linux-input` on 2026-12-30 ([C047](upstream-prs/047-kernel-input-async-rcu-detach.md)) and backported onto the installed Portal `/boot/KERNEL` (`65c2e3e1…38cbd`). |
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

## Mirror check, 2026-12-08

Confirmed: the public fork mirrors and local mirror branches were fast-forwarded without force and read back at zero ahead and zero behind their upstreams: Omarchy `quattro` (`e828d50c0073`), packages `master` (`b0ee83d7bce6`), ROCKNIX `next` (`a6baf9f9376e`), Linux `master` (`b83b037f934e`, `v7.4-rc6` tagged), and Mesa `main` (`65315b54f0d5`, with `26.3` still at `mesa-26.3.1`). `omarchy-local-ai` (`7026cdfbdb21`), `omarchy-gamepad-mapping` (`8e22bcba96f5`), `moarchy-keyboard` (`1a4585d986b3`), and `omarchy-emacs` (`83227d75fb62`) already matched their upstreams.

Local checkouts of `TechLuddite/omarchy` `portal-integration` (`e828d50c0073`), `TechLuddite/odin2-portal-hardware` (`90f777070635`), and `TechLuddite/luddite-voice-osd` (`6eeeac5a1e8e`) were fast-forwarded cleanly. `TechLuddite/omarchy-mobile` returned HTTP 404 on GitHub. All contribution branches, kernel rollback pin `44d4158f1758`, and controller submodule pin `67c2aa53` were preserved. On the Portal, reviewed update bank `20261209T061233Z` applied 17 signed packages (`omarchy-dev 4.6.0.r8981.ge828d50-1`, `mesa 1:26.3.1-3.1`, `hyprland 0.57.2-17`) with Steam guest Mesa matching the host, and `odin2-portal-hardware` `90f777070635` was deployed to a fresh plugin directory.

## Mirror check, 2026-12-11

Confirmed: all behind public fork mirrors and local mirror branches were fast-forwarded without force and read back at zero ahead and zero behind their upstreams: Omarchy `quattro` (`dfd243718edf`, +15 commits), `omarchy-pkgs` `master` (`0058ad426100`, +269 commits), `omarchy-local-ai` `master` (`08e6a0ca8b79`, +4 commits), ROCKNIX `next` (`b7ef96ea8175`, +11 commits), Linux `master` (`b3b75d4f18c4`, +218 commits), and Mesa `main` (`b674f36ca592`, +237 commits). `omarchy-gamepad-mapping` (`8e22bcba96f5`), `moarchy-keyboard` (`1a4585d986b3`), and `voxtype` `dev` (`2b5eca094089`, held untouched alongside `feat/hexagon-npu` `4a0acd36`) already matched their upstreams.

All contribution, integration, and rollback branches were preserved (`omarchy-local-ai` PRs `#232`/`#233` had zero overlap with the 4 TensorFold upstream commits). On the Portal, reviewed update bank `20261211T082703Z` applied 47 signed packages (`omarchy-dev 4.6.0.r8996.gdfd2437-1`, `omarchy-settings-dev 4.6.0.r8996.gdfd2437-1`, `hyprland 0.57.2-18`, `wireplumber 0.5.21-1`, `pi-coding-agent 1.9.0-1`; zero `voxtype-bin`, `mesa`, or kernel/boot changes) inside the sandboxed `odin-portal-update.service` unit (`package-exit: 0`, `visudo -c` clean including `/etc/sudoers.d/00-wheel` and new `omarchy-network-speedtest`, `guest-mesa-check: clean`, live Hexagon `HTP0` `voxtype.service` untouched and `active`). New Omarchy migration `1796196139.sh` is x86 Intel VA-API only (`omarchy-hw-x86 || exit 0`) and held cleanly.

## Mirror check and Portal update, 2026-12-21

Confirmed: all behind public fork mirrors and local mirror branches were fast-forwarded without force and read back at zero ahead and zero behind their upstreams: Omarchy `quattro` (`4d9abe893`, +547 commits), `omarchy-pkgs` `master` (`56e8e4f7`, +1,349 commits), `omarchy-local-ai` `master` (`4325c69`, +200 commits), ROCKNIX `next` (`38d6803dc7`, +61 commits), Linux `master` (`c912c0c963de`), and Mesa `main` (`3b63fbe00ec`, +929 commits). `voxtype` `dev` (`2b5eca094089`), `omarchy-gamepad-mapping` (`8e22bcba96f5`), and `moarchy-keyboard` (`1a4585d986b3`) already matched their upstreams. `peteonrails/voxtype#1228`, `omacom/omarchy-pkgs#2116`, `omarchy-controller-control#15`, and `moarchy-keyboard#1` remain `MERGEABLE`. `omacom/omarchy-local-ai#232` (`47b8f66`) and `#233` (`077e21e`) were rebased onto `4325c69`, verified with `./omarchy-local-ai validate .` and `./tests/engine-test.sh`, pushed, and confirmed `MERGEABLE`.

On the Portal, pre-update Snapper root snapshot `#2` was created, then reviewed update bank `20261222T023656Z` applied 190 signed packages inside the sandboxed `odin-portal-update.service` unit (`omarchy-dev 4.6.0.r9543.g4d9abe8-1`, `omarchy-settings-dev 4.6.0.r9543.g4d9abe8-1`, `mesa 1:26.3.2-4`, `vulkan-freedreno 1:26.3.2-4`, `hyprland 0.57.2-25`, `quickshell 0.3.2.r7.g2b4501a-18`, `systemd 262.3-1`, `alsa-ucm-conf 1.2.16.1.r45.gd260eed-14`, `owe 0.2.21-6`, `package-exit: 0`, `visudo -c` clean, 24 new Omarchy migrations reviewed and held). Steam x86_64 guest Turnip drivers were updated in lockstep to GPG-verified `1:26.3.2-2` (`native/update-steam-guest-turnip.sh`), with `/usr/local/libexec/odin-steam-guest-mesa-check` clean and `portal-state` passing `0 failed of 27 checks`. `mise` upgraded `node` to `26.15.1`, and outside-pacman ARM64 apps were updated to `bw 2026.11.2`, `ollama 0.40.25`, and `LM Studio 0.4.32-3`.

## Portal update and upstream audit, 2026-12-23

On the Portal, pre-update Snapper root snapshot `#3` was created, then reviewed update bank `20261223T215228Z` applied 31 signed packages inside the sandboxed `odin-portal-update.service` unit (`package-exit: 0`, `visudo -c` clean, `guest-mesa-check` clean, 0 new Omarchy migrations): `omarchy-dev 4.6.0.r9575.ga94a472-1`, `omarchy-settings-dev 4.6.0.r9575.ga94a472-1`, `omarchy-themes-{backgrounds,intros,loops} 2026.12.23.1-1`, `hyprland 0.57.2-27`, `omarchy-hyprland-titlebars 0.7.4-16`, `omakade 2.0.1-1`, `obsidian 1.16.2-1`, `omarchy-local-ai 0.27.0-1`, `pi-coding-agent 1.11.0-1`, `alsa-ucm-conf 1.2.16.1.r45.gd260eed-16`, `pam 1.7.4-1`, `git 2.98.0-1`, plus the 5 agent and CLI packages replacing orphaned mise copies (`claude-code 2.1.357-1`, `openai-codex 0.180.0-1`, `opencode 2.6.7-2`, `crush-bin 1.1.0-1`, `github-cli 2.108.0-1`). `vulkan-mesa-implicit-layers` was intentionally held at `1:26.3.2-2` (excluding `extra`'s `1:26.3.3-1`) while `omacom/omarchy-pkgs#6321` (`mesa 26.3.3-2`, draft) stays unmerged so host Mesa and Steam guest Turnip remain uniformly on `26.3.2`. Orphaned mise copies for `claude`, `codex`, `opencode`, `crush`, and `gh` were uninstalled and reshimmed (leaving only `node 26.15.1`), stock agent skills were re-linked, `grok` updated to `1.0.116`, user Flatpaks updated (`org.freedesktop.Platform.GL.default 26.2.8`, `org.gnome.Platform 51`), and Luddite Scout-checked `tcballard/omarchy-plugin-orb` `0.4.0` (`9db04a1976b1`) was deployed into fresh plugin directory `io.github.tcballard.orb.local-0.4.0` (backup in `~/.local/state/orb-deploy/20261223T215516Z/`). After a clean reboot, `portal-state` passed `0 failed of 27 checks`.

The full 2026-12-23 upstream catalog audit confirmed [C034](upstream-prs/034-kernel-q6apm-dai-ack.md) merged in mainline Linux (`a81d29df131f`, `164041af6c`, `0fe506c81cc4`), [C039](upstream-prs/039-kernel-sm8550-fastrpc-iova-limit.md)'s abort-path leak resolved in Linux `v7.4` (`28b1f55cba43`), [C020](upstream-prs/020-app-icon-fallback.md) resolved upstream by `omacom/omarchy#20751`, and [C021](upstream-prs/021-qt-color-overlap.md) resolved for the Portal. See [docs/upstream-prs/README.md](upstream-prs/README.md).

## Portal Omi and Mesa 26.3.3 update, 2026-12-29

On the Portal, pre-update Snapper root snapshot `#5` was created, an unowned 2026-09-08 `/usr/share/omarchy/shell/plugins/bar/indicators/Dictation.qml` conflict was backed up (`~/.local/state/omarchy-update-20261229/Dictation.qml.bak`) and removed, and reviewed update bank `20261229T080406Z` applied 95 signed packages inside the sandboxed `odin-portal-update.service` unit (`package-exit: 0`, `visudo -c` clean, `0` failed system/user units): `omarchy-dev 4.6.0.r9959.g004bdad-1` (Omi), `omarchy-settings-dev 4.6.0.r9959.g004bdad-1`, `omarchy-omi-voice 0.10.2-2` (Pocket-TTS streaming + Silero VAD), `omarchy-local-ai 0.33.0-1`, `mesa 1:26.3.3-2`, `vulkan-freedreno 1:26.3.3-2`, `vulkan-mesa-implicit-layers 1:26.3.3-1`, `hyprland 0.57.2-33`, `uwsm 0.28.0-1`, `systemd 263-1`, `alsa-ucm-conf 1.2.16.1.r45.gd260eed-20`, `claude-code 2.1.358-1`, `pi-coding-agent 1.12.0-1`, plus new dependency `resvg 0.51.0-1`. `voxtype-bin` was held at `1.4.1-1` (preserving 40x RT Hexagon NPU Parakeet) and `omarchy-dictation` was not installed (preventing CPU `hearing.py` from bypassing Hexagon STT). Steam x86_64 guest Turnip drivers were updated in lockstep to GPG-verified `1:26.3.3-1` (`native/update-steam-guest-turnip.sh`), with `/usr/local/libexec/odin-steam-guest-mesa-check` clean.

The combined Omi user voice overlay (`portal/omi-voice-stack` `1cd37cdfc`: `004bdadef` + `#24949` `faa4f7e04` + warm Claude session + Pocket-TTS worker scheduling; `voice-test.sh` passing) was deployed into `~/.local/share/omarchy-voice-omi/` with `~/.config/omarchy/voice.json` set to `"brain": "agent claude"` (keeping `Luddite-Voice-Router-Granite-350M` v3 on Adreno Vulkan as Tier-1 on top of warm Claude Code). Head-to-head synthetic loopback TTS benchmarks on Snapdragon 8 Gen 2 compared `omarchy-omi-voice` (`libptts.so` CPU streaming, 62 MB `gradium/phonon-31m-en`, 165 MiB RSS delta) against `odin-kokoro-hexagon.service` (`HTP0` 0-split, 529 MiB resident): Pocket-TTS achieved 32-58 ms TTFA and 6.95x-9.31x RT while bursting ~5.0 CPU cores (1.63-6.74 CPU-s), whereas Hexagon Kokoro-82M achieved 570-3,310 ms TTFB and 3.99x-4.28x RT at 0.18-0.28 host CPU cores (0.16-0.59 CPU-s). Pinning Pocket-TTS to Prime core `cpu7` (`RAYON_NUM_THREADS=1`, `nice +10`) cut CPU burn 3.8x (`1.47s` vs `5.65s` on a 10.6s utterance) at 20-26 ms TTFA / 7.1x RT, and adding PipeWire real-time scheduling (`native/audio/`: `LimitRTPRIO=95`, raising `data-loop.0` from `SCHED_OTHER` to `SCHED_FIFO` priority `88`) eliminated CPU-load audio scratchiness; `odin-kokoro-hexagon.service` was then disabled to reclaim ~529 MiB RAM. After a clean reboot, all Portal services came up active with `0` failed system/user units and `omarchy-voice doctor --json` reporting `ready: true`.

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
