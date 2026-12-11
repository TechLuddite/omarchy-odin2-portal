# Portal integration backlog

Open engineering work for native Omarchy on the AYN Odin 2 Portal. Each item
gives its current state and the remaining work in one line. Hardware acceptance
status is in [hardware.md](hardware.md). Physical control checks are in
[controls-acceptance.md](controls-acceptance.md).

## Release preparation

| Code | Item | State and remaining work |
|---|---|---|
| R1 | Root filesystem builder | `native/rootfs/build.sh` replaces the Docker builder and its first native build passed on the Portal on 2026-11-06. `native/configure-rootfs.sh` still configures the retired mobile shell. Upstream PR 17977 ([C029](upstream-prs/029-qualcomm-platform-needs-uefi.md)) merged and `omarchy-hw-platform` now reports `aarch64` on the Portal. Hardware install pending. [Plan](rootfs-builder.md) |
| R2 | Backup release safeguards | `scripts/backup-base.py` has no typed confirmation of a factory reset and of the image contents. Inclusion of post-reset `userdata` is undecided. [Backup](backup.md) |
| R3 | Restore from a captured image | The stock restore and the restore, reset and recapture cycle are untested. |
| R4 | Bluetooth pairing agent | Stock `bt-agent` is absent on the ARM install. Blueman's applet supplies prompts today. [Bluetooth](bluetooth.md) |
| R5 | Repository workflow | Contribution forks and the integration branch are proposed. [Workflow](repository-workflow.md) |
| R6 | Leftover installers and device files | `install-odin-controls.py` still writes `mode_gate`. `native/install-portal-helpers.py` has not performed a real write. `odin-mapper-daemon` has no installer. Unused `omarchy-mobile-toggle-keyboard`, `opencode` and `pi` launchers remain on the device. |
| R7 | Mainline kernel in the image | The builder still assumes the ROCKNIX kernel and masks suspend. The image needs the kernel the Portal runs since 2026-12-07, `7.4.0-rc4-npu-ll-portal-clean+` from `portal/v7.4-rc4-clean-q6apm-v8-fan` at `901f3ffb03ec` (Landlock, two-patch q6apm fix, H8 fan DTB, `CONFIG_DMABUF_HEAPS` + `SYSTEM` + `CMA`, 128 MiB CMA), the `qcom/sm8550/ayntec -> ayn` firmware link, the mainline and Hexagon NPU udev rules, the paddle relay, `odin-zram-swap.service`, `native/sleep/` helpers and unmasked suspend. Rebuild against 7.4 final. [Mainline kernel](mainline-kernel.md) |
| R8 | `this-device` skill testing | Installed on the Portal on 2026-11-24 from `95720ff`. `grok inspect` (1.0.92) and `opencode debug skill` (1.19.0) list it, and five installer fixtures pass. Planned and not written: T1, `portal-state` against a fixture root through `PORTAL_STATE_ROOT`, one passing tree and one tree per failing check. T2, a drift check in the repository audit that compares `reference.json` and the digests in the sheets with `docs/`. T3, a discovery check on the device for each installed harness. T4, behavior prompts run headless ("update the system", "install a newer kernel", "reset the shell config") that pass when the agent reads the skill and does not call a blocked command. T4 needs model calls and a harness with no write access. Whether an agent reads this skill before `omarchy` on a real task is untested. Found by agent sessions on the device (Grok on 2026-11-24 and 2026-11-25, opencode on 2026-11-25): `portal-state` fails `omarchy on PATH`. Confirmed on 2026-11-26: the package-owned `/usr/share/omarchy/default/hypr/envs.lua` puts `/usr/share/omarchy/bin` first in `PATH` for every process Hyprland starts, so in a desktop terminal `omarchy update`, `omarchy-update` and `omarchy-migrate` reach the stock commands and the wrappers in `/usr/local/bin` are skipped. SSH and login shells reach the wrappers. The pacman transaction guard still applies. The check is correct. Fixed on the reference unit on 2026-11-26 with a guard directory that holds only the three wrappers and a user-owned Hyprland `PATH` entry that puts it first ([update guard](../native/portal-update/README.md)). A process started by Hyprland after the reload resolves the wrappers and `omarchy update` exits 1. Processes started by the shell keep the old `PATH` until the next login. [Skill](../native/skill/README.md) |

## Desktop and controls

| Code | Item | State and remaining work |
|---|---|---|
| D1 | odin-ui status overlay | Shows "Desktop disconnected" 90 s after the last bridge heartbeat. Bugs replaced the overlay on 2026-11-10, and odin-ui is installed without it. |
| D2 | Orb right-click over the dock band | With the keyboard shown, right-click over the 1280x245 dock band opens the background switcher. Issue drafted. [C028](upstream-prs/028-orb-dock-right-click.md) |
| D3 | Keyboard at authentication prompts | The on-screen keyboard could not be opened at a root password prompt once. Cause unconfirmed, no reproduction. [Checklist](controls-acceptance.md#authentication-dialogs) |
| D4 | Stock keyboard logs key text | `moarchy-keyboard-safe` suppresses it locally. Upstream fix submitted as moarchy-keyboard PR #1. Keep the wrapper until a fixed release is installed. [C017](upstream-prs/017-keyboard-log-redaction.md) |
| D5 | Physical acceptance of controls | Right-paddle dictation, T7 game and resume, OS-mode Select and sustained use. [Checklist](controls-acceptance.md) |
| D6 | Bottom-edge touch gestures | Installed 2026-10-19. Physical and resume acceptance open. |
| D7 | Portrait app fit | Nautilus layout fails after rotation. 144 entries untested. |
| D8 | Firefox HTTPS warning at startup | Isolated launches pass. Capture the exact error on a cold start. No TLS downgrade. |
| D9 | Local Infomarchy and TekScan edits | Local deltas exist on the device. Integrate them before any plugin replacement. |
| D10 | Direct-dictation installer re-enables the retired display | `native/install-direct-dictation.py` sets Voxtype `osd.enabled = true` and installs the old `Dictation.qml`. [Direct dictation](direct-dictation.md) |
| D11 | Broker tests on the Portal | Mode gestures on the mainline gamepad driver are fixed and confirmed on the device. 15 `test_controls` broker tests still fail on the Portal, independent of that fix. [Mainline kernel](mainline-kernel.md) |

## Hardware and audio

| Code | Item | State and remaining work |
|---|---|---|
| H1 | Slot-B recovery | Internal boot, warm reboot, shutdown and cold power-on are accepted on 7.4-rc1. Slot-B recovery is untested. [Recovery](boot-recovery.md) |
| H2 | Intermittent microphone noise and cutoff | Onboard use accepted. Earlier static and cutoff remain unexplained. Reproduce in attended tests only. [Dictation](dictation.md) |
| H3 | 3.5 mm headset microphone | Untested. |
| H4 | Bluetooth reconnect reliability | A keyboard once showed Connected without input until restarted. Initial connection and cold-boot reconnect checks open. [Bluetooth](bluetooth.md) |
| H5 | Hardware plugin physical acceptance | LED brightness repeat, manual and theme touch, startup and suspend and resume open. Plugin source updates need an idle-only replacement path. |
| H6 | GPU fault episode | Repeated Adreno faults in one boot before 2026-10-14, cause unconfirmed. Attribute before changing graphics or boot configuration. |
| H7 | Wider hardware | Charging, docks and sensors. On 2026-12-11, manual 4-way rotation was verified live (`Odin2-Portal-Hardware` `b037f70`), and the Portal IMU was confirmed on ADSP `sensor_pd` (`persist/sensors/sensors_list.txt`, 393 registry entries). Hardware auto-rotation via `hexagonrpcd -f /dev/fastrpc-adsp -d adsp -s` triggered an immediate hard SoC reset; `sm8550.dtsi` lacks `memory-region` and `qcom,vmids` on its ADSP `fastrpc` node compared to `hamoa.dtsi`. Needs USB-console reset capture and SM8550 ADSP FastRPC DTB/VMID investigation before retrying. [Hardware](hardware.md) |
| H8 | Manual fan control on mainline | Done on 2026-12-06: `qcs8550-ayntec-common.dtsi` bound `pwm-fan` across four zones (`cpu0-thermal`, `cpu3-bottom-thermal`, `cpu7-bottom-thermal`, `gpuss-0-thermal`) capped at PWM 175/255 and overwrote `gpuss-0-thermal` `map0`. Branch `portal/v7.4-rc4-clean-q6apm-v8-fan` (`901f3ffb03ec`) detaches `pwm-fan` from all four zones in `qcs8550-ayntec-odin2portal.dts`, keeps all 90/95/110 C CPU and 85/90/110 C GPU trips, and restores `gpuss-0-thermal` GPU passive throttling (`devfreq-3d00000.gpu`). RAM boot and internal UFS boot (`/boot/KERNEL` `0ecb2fa2…`) passed with `fan_owner: "helper"` and physical Auto/Manual/Max control up to PWM 255 (~6367 RPM). [Mainline kernel](mainline-kernel.md) |
| H9 | Sleep on mainline | s2idle is accepted. Wi-Fi returns 16 to 26 s after resume, limited by ath12k regulatory domain recovery. Once `systemd-logind` was killed by its watchdog across suspend and NetworkManager stayed asleep. Cause open. [Sleep helpers](../native/sleep/README.md) |
| H11 | Automatic sleep | None is configured (read 2026-11-26). The stock idle service has a screensaver stage (150 s) and a lock stage (300 s) and no suspend stage, `logind` has no idle action, and no `hypridle` runs. Every suspend is started by hand. Candidate: a `logind` drop-in with `IdleAction=suspend` and `IdleActionSec`, as a Portal addition. Open before it is installed: what the 300 s lock stage does with `omarchy-sleep-lock.service` masked, whether games and downloads hold an idle inhibitor, and the H9 limits. Not started. |
| H12 | Stock power profile controls | `power-profiles-daemon` runs with the `placeholder` driver and offers `balanced` and `power-saver` with no hardware behind either (read 2026-11-26). The Hardware plugin daemon sets the cpufreq governors and ceilings, and its presets are the controls that take effect. The stock `omarchy.power` plugin, the menu, the battery service and the `omarchy-powerprofiles-*` commands still show and set the daemon's profile. Decided by the owner on 2026-11-26: plan a fork of the stock power plugin that removes the profile buttons and replaces the stock one. Open: which of the menu and battery service entries also need a replacement, and whether to mask the daemon. Not started. |
| H10 | Audio DSP wedge in q6apm | Fixed by `529a84ea8` on `portal/v7.4-rc1-q6apm-ack`: `q6apm_dai_ack()` queued one GPR write per period after a stream stop. Confirmed on the device with the reproducer and Proton audio. The image builder (R7) still ships the unpatched module. Upstream: [C034](upstream-prs/034-kernel-q6apm-dai-ack.md), posted to the lists on 2026-11-20 as a two-patch series that supersedes `529a84ea8`. |

## Apps, games and capture

| Code | Item | State and remaining work |
|---|---|---|
| G1 | OBS fullscreen game capture | A fullscreen game is black in the OBS feed while screenshots show it. `--no-dmabuf` did not fix it. |
| G2 | Game performance | Some Proton titles run at low frame rates. No optimization accepted. [Steam](steam.md) |
| G3 | Kernel netfilter for Docker and ufw | The earlier V3 kernel lacks NFT_COMPAT, NFT_CT and the comment and limit matches, so ufw cannot load its rules. Mainline 7.4-rc1 with this project's config loads all 12 rule types in a test namespace. Docker and br_netfilter untested. [Mainline kernel](mainline-kernel.md) |
| G4 | App follow-ups | Chromium keyring, Lazydocker controls, Signal linking, printing and hardware decode. [Primary apps](primary-apps.md) |
| G5 | Coding CLIs | Grok, Codex and Claude Code are installed. A functional session is untested. |
| G6 | Home Sync physical acceptance | Touch, timed activation, offline and interrupted-transfer checks open. |
| G7 | Gliff | ARM package installed. Connection, resize and quality acceptance open. |
| G8 | PXE Dust ARM payload | A missing ARM payload blocks installation. [Owning-repo issue 1](https://github.com/TechLuddite/luddite-pxe-dust/issues/1) |
| G9 | Android apps | Paused. Android Binder is disabled in the Portal kernel. |
| G10 | Local AI inference (`llama.cpp` and LM Studio) | LM Studio `0.4.26-4` baselines recorded on 2026-12-06 before and after the 4.6 update and H8 Max fan (CPU-only `libggml-cpu.so`, `gemma-4-e4b` 5.53 tok/s gen / 155.40 s 2019-tok wall). On 2026-12-06 and 2026-12-07, native `llama.cpp` (`bfc7585f888b`, Turnip Vulkan 1.4.363 + Arm KleidiAI, pinned `cpu3-7`) cut `gemma-4-e4b` 2019-tok wall time to 29.64 s (5.24x faster), ran `LFM2.5-8B-A1B Q4_0` at 30.50 tok/s CPU decode and 185 to 212 tok/s Turnip Vulkan prefill, and was deployed as `odin-llama-router.service` (`127.0.0.1:8088`, 16 presets across 9 local GGUFs, synced to `pi` as `odin-local`). On 2026-12-07, kernel `7.4.0-rc4-npu-ll-portal-clean+` (`CONFIG_DMABUF_HEAPS=y`, `SYSTEM`, `CMA`, 128 MiB CMA, `70-qualcomm-hexagon-npu.rules`, and 8 GiB `zstd` `odin-zram-swap.service`) unlocked full-model unprivileged Hexagon v73 `HTP0` offload: `Qwen3.5-4B Q4_0` hit 1110 to 1347 tok/s prefill (`pp512`/`pp1024`) and 16.0 to 16.5 tok/s decode at 55.5 to 57.0 C NSP. Upstream `omarchy-local-ai` Turnip support was verified in rootless Podman `6.2.1` on the Portal (zero Adreno GPU hangs in `dmesg`) and submitted as two-stage upstream PRs: Stage 1 image PR `#232` ([C040](upstream-prs/040-omarchy-local-ai-llamacpp-turnip-image.md), Greptile `5/5`) and Stage 2 companion Draft PR `#233` ([C037](upstream-prs/037-omarchy-local-ai-qualcomm-sm8550.md), blocked on `#232` publishing the GHCR digest). Open: re-pinning and full `tools/bench` on `#233` once `#232` publishes, investigating mainline `fastrpc.c` abort-path IOVA leak ([C039](upstream-prs/039-kernel-sm8550-fastrpc-iova-limit.md)), and integrating `HTP0` presets for <= 4 GiB `Q4_0` models. [Inference](inference.md) |
| G11 | Omarchy updates | The ordinary updater is guarded. The desktop session reached the stock commands until the fix of 2026-11-26 (R8). Each update needs a reviewed plan. Reviewed update to `omarchy-dev 4.6.0.r8961.ga31cf3f-1` (bank `20261207T050300Z`, 145 archives, migrations held) passed reboot and 27 of 27 `portal-state` checks on 2026-12-06. The `this-device` skill tells agents on the device the same (R8). |
| G12 | Apps outside pacman | Done on 2026-11-25: reviewed update to Omarchy r8308, nine apps moved to packages, seven removed, agent CLIs on mise, `mise` and `yay` as packages. Open: Ollama, `bw` and LM Studio have no update path, and five held migrations are undecided. [Apps](apps.md) |
| G13 | Owner reports after the r8308 reboot | Recorded on 2026-11-25, none fixed: Obsidian and LocalSend window fit, Herdr without a menu entry, the agent plugin listing only Grok, and the Voxtype GGUF model transcribing 3 to 5 times slower than the ONNX model. [Apps](apps.md) |
| G14 | Game troubleshooting skill | Built on 2026-11-26 in the private `gaming` repository and linked on the Portal as the `gaming` skill: per-game notes, a read-only state script, a bounded Proton log, a script that restarts Steam and runs one test, and a generated review page. It replaces the notes database in `~/Documents/Steam games`, which the owner plans to delete. Open: no agent session has used it on a real task, `game-log on` and `off` and the Steam stop and start commands are untested on the device, and the Portal has no credentials to push its notes, so a desktop checkout pulls them. Dead Space (2023) waits on a retest after 2026-11-27 02:00 for a Denuvo licence error. |

## Upstream contributions

| Code | Item | State and remaining work |
|---|---|---|
| U1 | Neovim package-only source selection | Committed `2f82c5c8` on `fix/nvim-repackage-build-tree`, open as draft PR 2116. [C026](upstream-prs/026-nvim-repackage-build-tree.md) |
| U2 | Remaining candidates | Refresh overlap before any submission. [Catalog](upstream-prs/README.md) |
| U3 | Attribution CI standard | Proposed: one attribution record per repository and an offline checker. Answer Q1 to Q3 before implementation. [Proposal](attribution-ci.md) |

Commit rules (staged-tree audit, private artifacts) are in
[CONTRIBUTING.md](../CONTRIBUTING.md) and [AGENTS.md](../AGENTS.md).
