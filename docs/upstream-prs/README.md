# Upstream contribution catalog

Fixes found while porting Omarchy to the AYN Odin 2 Portal, tracked as one card
per proposed upstream change. Each card states the problem, the owning
project, the proposed scope, credits, evidence and the remaining checks.
[contribution-catalog.json](contribution-catalog.json) is the structured index,
and [upstream-review.json](upstream-review.json) records the upstream
revisions and related PRs checked for overlap.

Card numbers are stable identifiers. C024 and C025 are unused.

## Cards

| Card | Change | Owner | State |
| --- | --- | --- | --- |
| [C001](001-bluetooth-bond-state.md) | Distinguish Bluetooth trust, pairing and saved bonds | omarchy-mobile | [PR #1](https://github.com/SimonSchubert/omarchy-mobile/pull/1) closed unmerged (2026-11-29) |
| [C002](002-controller-back.md) | Keep dedicated Back input distinct from Select | Controller Control | Merged |
| [C003](003-controller-touch-editor.md) | Ordinary-window mapper with searchable live shortcuts | Controller Control | Covered by merged work |
| [C004](004-chromium-host-paths.md) | Resolve Chromium native-message helper paths | Owner unconfirmed | Retired (2026-12-23; `omarchy-mobile` retired on Portal, no upstream reproducer) |
| [C005](005-emacs-scoped-setup.md) | Avoid a full theme switch during Emacs setup | omarchy-emacs | [PR #15](https://github.com/scottjones/omarchy-emacs/pull/15) open (2026-11-29, 0 comments), [comment on PR #11](https://github.com/scottjones/omarchy-emacs/pull/11#issuecomment-6836125032) |
| [C006](006-nvim-build-pin.md) | Pin the LazyVim starter, preserve the build home | Omarchy packages | `C006-PIN` resolved upstream (`8b982ff65a`), `C006-HOME`/`C006-META` need refresh |
| [C007](007-mobile-dialog-size.md) | Keep file and render dialogs within handheld bounds | omarchy-mobile | Retired (2026-12-23; `omarchy-mobile` retired on Portal) |
| [C008](008-portal-microphone.md) | Portal onboard microphone through DMIC3/SWR_MIC7 | ROCKNIX | [PR #3514](https://github.com/ROCKNIX/distribution/pull/3514) merged |
| [C009](009-arm-recipes-overlap.md) | Existing ARM recipes, avoid duplicate PRs | Omarchy packages | Existing upstream work |
| [C010](010-docker-kernel.md) | Docker firewall kernel prerequisites | ROCKNIX | Research (`CONFIG_NFT_CT` still unset; Portal moved to mainline kernel) |
| [C011](011-fullscreen-capture.md) | Fullscreen black capture | wf-recorder | Research |
| [C012](012-theme-license-notices.md) | License notices for cached theme plugins | Omarchy packages | Research |
| [C013](013-selectable-keyboard-hooks.md) | Let the mobile shell dismiss an alternative keyboard | omarchy-mobile | Retired (2026-12-23; `omarchy-mobile` retired on Portal) |
| [C014](014-gamepad-mode-isolation.md) | Gate desktop gamepad actions while games own input | Controller Control | Covered by merged work |
| [C015](015-responsive-app-drawer.md) | Derive app-drawer columns from usable width | omarchy-mobile | Retired (2026-12-23; `omarchy-mobile` retired on Portal) |
| [C016](016-overview-window-previews.md) | Bounded per-window previews in the overview | omarchy-mobile | Retired (2026-12-23; `omarchy-mobile` retired on Portal) |
| [C017](017-keyboard-log-redaction.md) | Keep entered text out of keyboard diagnostics | moarchy-keyboard | [PR #1](https://github.com/SimonSchubert/moarchy-keyboard/pull/1) open (`MERGEABLE`; Portal replaced with `Luddite-OSK`) |
| [C018](018-controller-key-aliases.md) | Accept more Hyprland/XKB key names in mapper actions | Controller Control | [PR #4](https://github.com/perminder-klair/omarchy-controller-control/pull/4) merged |
| [C019](019-controller-auxiliary-inputs.md) | Explicit option for auxiliary media-key input | Controller Control | Needs refresh |
| [C020](020-app-icon-fallback.md) | Keep app icons visible when themed lookup is empty | Omarchy AppLibrary | Resolved upstream by [PR #20751](https://github.com/omacom/omarchy/pull/20751) (verified on Portal 2026-12-23) |
| [C021](021-qt-color-overlap.md) | Qt 6.12 palette compatibility | Omarchy | Resolved for Portal (merged `#14553`/`#14845`, stock Omarchy runs clean on Qt 6.12) |
| [C022](022-portal-rear-paddles.md) | Expose the Portal rear paddles in the board device tree | ROCKNIX | Needs refresh |
| [C023](023-package-license-files.md) | Install the MIT notices in Try and Omazed packages | Omarchy packages | [Issue #5465](https://github.com/omacom/omarchy-pkgs/issues/5465) open (`omarchybot` confirmed all 24 recipes on 2026-12-25, awaiting maintainer approval for per-package fixes) |
| [C026](026-nvim-repackage-build-tree.md) | Neovim package-only source isolation | Omarchy packages | [PR #2116](https://github.com/omacom/omarchy-pkgs/pull/2116) open (Greptile 5/5, `MERGEABLE` on `master` `dba5718a514a`) |
| [C027](027-controller-os-mode-grab-note.md) | Document that OS mode hides the controller from other readers | Controller Control | [PR #15](https://github.com/perminder-klair/omarchy-controller-control/pull/15) open (`MERGEABLE`) |
| [C028](028-orb-dock-right-click.md) | Orb right-click skips the dock's transparent band | Orb | [Issue #17](https://github.com/tcballard/omarchy-plugin-orb/issues/17) open (Portal updated to Orb `0.4.0` with dock off) |
| [C029](029-qualcomm-platform-needs-uefi.md) | Snapdragon detection requires UEFI | Omarchy | [PR #17977](https://github.com/omacom/omarchy/pull/17977) merged |
| [C030](030-kernel-htr3212-leds.md) | HTR3212 joystick ring LEDs in IS31FL32xx | Linux | Draft, held on Jun Yan's active `v2` `is31fl32xx` series (lore checked 2026-12-25) |
| [C031](031-kernel-ayn-odin2-gamepad.md) | AYN Odin 2 gamepad driver with rear grips | Linux | Draft, face-button codes open; Aaron Kling posted `gpio-keys` macro keys `2026-12-24` (settles grip placement) |
| [C032](032-kernel-portal-touch-orientation.md) | Portal device tree touch orientation | Linux | [Submitted 2026-12-25](https://lore.kernel.org/linux-arm-msm/LV5PR84MB4026E59F60C5868BF643E485A724A@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/) (`95bed82c618c` on `v7.4`, `Cc: stable`); Aaron Kling replied `2026-12-26 02:44 UTC` asking maintainers for expected DT standard and consistency across all QCS8550 AYN/Retroid boards |
| [C033](033-sdl-ayn-odin2-mapping.md) | SDL mapping for the Odin 2 gamepad | SDL | Draft, not sent |
| [C034](034-kernel-q6apm-dai-ack.md) | q6apm-dai playback DSP wedge after a stream stop | Linux | **Merged in mainline Linux** (`a81d29df131f`, `164041af6c`, merge `0fe506c81cc4`, Linux 7.5 merge window) |
| [C035](035-omarchy-first-run-masked-units.md) | Skip masked user units so first-run can complete | Omarchy | [PR #19944](https://github.com/omacom/omarchy/pull/19944) closed as duplicate of upstream [PR #19545](https://github.com/omacom/omarchy/pull/19545) (still open, `CONFLICTING`) |
| [C036](036-mesa-a740-mixed-version-hang.md) | A740 GPU hangs when two Mesa releases share the GPU across 26.3.1 | Mesa | [Issue 16976](https://gitlab.freedesktop.org/mesa/mesa/-/work_items/16976) open (Rob Clark questions unanswered) |
| [C037](037-omarchy-local-ai-qualcomm-sm8550.md) | Detect Qualcomm SM8550/Adreno 740 Turnip GPUs, runtime and recipes | omarchy-local-ai | [Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233) closed unmerged (`2026-12-24` by `dhh`: needs Snapdragon X2 laptop `tools/bench` results); kept on fork |
| [C038](038-kernel-portal-fan-thermal-zones.md) | Portal device tree `pwm-fan` detachment (`H8`) and mainline `gpuss-0-thermal` `map0` GPU cooling-map fix | Linux | Resolved in ROCKNIX ([PR #3708](https://github.com/ROCKNIX/distribution/pull/3708)); mainline `gpuss-0-thermal` fix [submitted 2026-12-25](https://lore.kernel.org/linux-arm-msm/LV5PR84MB4026C30959A93567A65D3C80A724A@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/) (`upstream/ayntec-gpuss-cooling-map-v1-signed` `70bb5b44c60a` on `v7.4`, `Cc: stable`), awaiting review |
| [C039](039-kernel-sm8550-fastrpc-iova-limit.md) | SM8550 FastRPC 32-bit CDSP IOVA limit and abort-path leak | Linux | Abort-path `-ERESTARTSYS` leak **resolved upstream in Linux `v7.4`** (`28b1f55cba43`); 32-bit CDSP IOVA limit remains research |
| [C040](040-omarchy-local-ai-llamacpp-turnip-image.md) | Add `llamacpp-turnip` ARM64 Vulkan image for Qualcomm Adreno GPUs | omarchy-local-ai | [PR #232](https://github.com/omacom/omarchy-local-ai/pull/232) closed unmerged (`2026-12-24` by `dhh` with `#233`: pin Mesa version if returning with X2 laptop benchmarks); kept on fork |
| [C041](041-superwhisper-adreno740-turnip-asr.md) | Superwhisper Adreno 740 Turnip Vulkan ASR corruption and 1-thread CPU fallback | Superwhisper (proprietary) | Research (closed-source vendor report; Omarchy deferred Superwhisper migration in `#24141`) |
| [C042](042-voxtype-aarch64-vulkan-and-hexagon.md) | Voxtype `aarch64` Vulkan GGUF worker, graceful EOF worker shutdown, and Qualcomm Hexagon v73 CDSP NPU offload | Voxtype | EOF shutdown ([PR #1228](https://github.com/peteonrails/voxtype/pull/1228)) **landed in `v1.4.1`** via `#1253` (2026-12-25); Hexagon NPU open as [Draft PR #1250](https://github.com/peteonrails/voxtype/pull/1250) (`MERGEABLE`, waits for `#1188`); `v1.4.0+` shifted default GGUF execution to in-process `native-engine` (`voxasr`) |
| [C043](043-omarchy-powerprofiles-placeholder.md) | Ignore placeholder-only `power-profiles-daemon` profiles | Omarchy | [PR #24739](https://github.com/omacom/omarchy/pull/24739) open (`MERGEABLE`, `omarchybot` **Recommend: Merge**, head `16d96dd31`, independently tested by `a-polle` across 5 Intel machines, 7/7 CI green, screenshots attached) |
| [C044](044-omarchy-voice-stt-endpoint.md) | Allow Omavoice to route STT to a local OpenAI-compatible endpoint | Omarchy | [PR #24949](https://github.com/omacom/omarchy/pull/24949) open (rebased onto Omi `004bdadef` at `a2dcec0a9` on 2026-12-29, `MERGEABLE`, 6/6 CI green, Greptile `5/5`, deployed as user overlay on Portal) |
| [C045](045-llamacpp-hexagon-pad-reflect-conv-transpose-1d.md) | Hexagon HTP `PAD_REFLECT_1D` and `CONV_TRANSPOSE_1D` ops | llama.cpp | [PR #36003](https://github.com/ggml-org/llama.cpp/pull/36003) open (submitted 2026-12-26, head `26d603b2b`, `test-backend-ops` 100% pass on SM8550 `HTP0`, merged on fork `portal-integration` via `TechLuddite/llama.cpp#1`) |
| [C046](046-omarchy-omi-speech-hybrid-cores.md) | Keep Omi's speech worker on fast physical cores | Omarchy | [PR #25664](https://github.com/omacom/omarchy/pull/25664) open (submitted 2026-12-29, head `389b1dc5c` on Omi `004bdadef`, cuts Snapdragon 8 Gen 2 TTFA 30-35 ms to 14-19 ms and CPU burn -41% via thread-local `sched_setaffinity` + `nice +10`) |
| [C047](047-kernel-input-async-rcu-detach.md) | Avoid blocking `synchronize_rcu()` on `/dev/input/*` char device close | Linux | [Submitted 2026-12-30](https://lore.kernel.org/linux-input/LV5PR84MB402680EE58CB563C05E19A6EA720A@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/) (4-patch `kvfree_rcu()`/`kfree_rcu()` + `dev->event_lock` series on `v7.5-rc1` `f69035c81d74`; backported to Portal `/boot/KERNEL` `65c2e3e1…38cbd`, cuts `SDL_Init` `973.72 -> 62.39 ms` and cold Wine/Proton launch `-0.9 to -1.36 s`) |
| [C048](048-steam-runtime-tools-trivial-provider-locales.md) | Skip trivial `C`/`POSIX`-only graphics provider `lib/locale` dirs in `pressure-vessel` | steam-runtime-tools | [Issue #889](https://github.com/ValveSoftware/steam-runtime/issues/889) open (submitted 2026-12-30, DCO branch `fix/skip-trivial-provider-locales` `4a48010a` on `TechLuddite/steam-runtime-tools`; `9/9` `test-utils` on `x86_64`/`aarch64`, saves `-1.44 to -1.89 s` on Portal `FEX + SLR4`) |
| [C049](049-fex-fexserver-detach-stdio.md) | `FEXServer` holds inherited stdio open when daemonizing until `PersistentTimeout` expires | FEX-Emu | [Issue #6280](https://github.com/FEX-Emu/FEX/issues/6280) open (filed 2026-12-30 as bug report only per `FEX/CONTRIBUTING.md` AI policy; local reference branch `fcd4172` kept on `TechLuddite/FEX`) |
| [C050](050-wine-winebus-sdl-mappings-corruption.md) | `winebus.sys` heap corruption and uninitialized pointer write in `sdl_bus_load_mappings()` | Wine | [Bug 61164](https://bugs.winehq.org/show_bug.cgi?id=61164) open (filed 2026-12-30 as bug report only per WineHQ Clean Room policy; `dlls/winebus.sys/main.c:1091-1156` on `12.0-rc3` `4b6832c74120`) |
| [C051](051-fex-btcpuprocessterm-suspend-hang.md) | WOW64 / ARM64EC `BTCpuProcessTerm()` -> `SuspendAllThreads()` infinite loop on exit (`STATUS_ACCESS_DENIED`) | FEX-Emu | [Issue #6281](https://github.com/FEX-Emu/FEX/issues/6281) open (filed 2026-12-30 as bug report only per `FEX/CONTRIBUTING.md` AI policy; local `libwow64fex.dll`/`libarm64ecfex.dll` built from `TechLuddite/FEX` `42bb339` deployed on Portal, confirmed clean fast DiRT 3 exit) |
| [C052](052-fex-windows-sync-alert-isolation.md) | WOW64 / ARM64EC internal WinAPI sync shims consume guest `NtWaitForAlertByThreadId` wakeups (5 s freezes / deadlocks) | FEX-Emu | Confirmed on [Issue #6236](https://github.com/FEX-Emu/FEX/issues/6236#issuecomment-8251351362) (2026-12-31, trace & verification only per `FEX/CONTRIBUTING.md` AI policy; local `libwow64fex.dll`/`libarm64ecfex.dll` built from `TechLuddite/FEX` `portal/wow64-fixes` `d86d934` carrying C051+C052 deployed on Portal, confirmed clean on *Alien: Isolation* and *DiRT 3*) |

State meanings: "Needs refresh" means the local evidence is older than the
current upstream branch and the overlap must be rechecked before a patch.
"Research" means a problem is confirmed but no accepted fix exists. "Existing
upstream work" means a related change is already proposed or merged upstream.

## Readiness check, 2026-11-12

Confirmed through GitHub and local Git inspection. The detailed observations are in
`upstream-review.json` under `readiness_refresh_20261112`. Earlier source-review
dates remain in force for cards outside this check.

The Omarchy, package, ROCKNIX and Linux fork mirrors were fast-forwarded to the
upstream revisions checked. The mobile and keyboard mirrors already matched
upstream. The controller fork now defaults to its synced `master`, as approved
by the maintainer. Its older `main` is preserved at `ba34545`, one commit ahead
and 42 behind upstream. Both branches and the default selection were read back.
Bugs has uncommitted work that this check did not change. Portal integration
branches and the controller submodule pin were preserved.

C001, C017 and C027 remain open with unchanged contribution heads and upstream
bases. C008 remains merged. C026 remains a draft with its Tests and Build
changed packages runs at `action_required`. C029 remains open with three
successful reported checks. Local Git merge checks for C026 and C029 against
the fetched upstream heads are clean. No source tests or hardware checks were
rerun, and no new contribution was submitted.

C004 was reviewed against current source. The package supplies compatibility
symlinks, while mobile intentionally omits Chromium setup. Keep its local
adaptation and require a supported-layout reproducer before an upstream patch.
C005 is the next scoped patch candidate, subject to a fresh source review and
comparison with its linked PRs #9 and #11.

## Readiness check, 2026-11-15

Details are in `upstream-review.json`
under `readiness_refresh_20261115` and in the refresh sections of cards 030,
031, 032 and 034.

No open contribution changed since 2026-11-12. C001, C017, C027 and C029 have
the same heads and no new comments or reviews. C026 is still a draft with its
runs at `action_required`. C028 issue 17 and the C005 comment on PR 11 have no
reply. Omarchy, the packages repository and ROCKNIX moved, and their fork
mirrors were fast-forwarded and read back. C026 and C029 still merge cleanly
onto the new bases.

The Linux candidates were checked against v7.4-rc3, `next-20261113` and their
subsystem trees. C031, C032 and C034 apply cleanly and no overlapping posting
exists on lore. C030 was rebased onto the LED tree as `upstream/htr3212-v4`,
which has not been compiled or run.

Card text found stale and not yet rewritten: the overlap lists of C009, C020
and C021, the revision in C019 and the omazed version in C023. New upstream
work to weigh at the next refresh of C004, C007 and C028 is listed in the
JSON record. New Snapdragon steps in Omarchy are gated only on the platform
check that C029 corrects.

## Readiness check, 2026-11-18

Details are in `upstream-review.json`
under `readiness_refresh_20261118`.

No open contribution changed since 2026-11-15. The only new activity is an
automated comment on Omarchy PR 17977 (C029) on 2026-11-18, which reports that
its classification is unsettled and asks nothing of the author.

The Linux candidates were checked against v7.4-rc3, `next-20261118`, the ASoC
`for-next` branch and the LED tree `for-leds-next` (`c92d6666f`). C030 (v4),
C031 (v5), C032 (v2) and C034 (v8) all apply. The ASoC tree gained error-path
changes in `q6apm-dai.c` that do not touch the playback queueing. Lore shows
no v9 of the is31fl32xx powerdown series, no v6 of the IS31FL3206 series and
no competing q6apm-dai fix. Two q6apm-dai commits appeared in the 6.6 stable
review queue on 2026-11-18. Both are already in v7.4-rc1, the base of C034.

The first outreach batch went to the original authors on 2026-11-18: four
emails covering the LED series plan (C030) and the gamepad driver credit and
protocol questions (C031). The private outreach tracker holds the recipients
and texts. The LED series posting waits for replies or for 2026-12-02.

## Submission, 2026-11-20

Details are in `upstream-review.json`
under `submission_20261120`.

C034 is the first Linux candidate on the lists. The maintainer sent the
two-patch q6apm-dai series with its cover letter on 2026-11-20 at 19:47 UTC,
and lore shows both patches threaded under the cover letter:
<https://lore.kernel.org/all/LV5PR84MB40268B01B9F458296BE453ACA7782@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/>

Lore was searched the same day for other q6apm-dai postings since 2026-11-19.
The only one is "[PATCH 4/4] ASoC: qcom: q6apm-dai: allow the mDSP IOMMU
path" by Mohit Sharma (2026-11-19). It changes one hunk in
`q6apm_dai_probe()` and does not overlap the C034 hunks in
`q6apm_dai_prepare()` and `q6apm_dai_ack()`.

Kernel series from this project go out with `git send-email`. The sender's
mail provider replaces the Message-ID of outgoing mail, which
`git send-email` 2.56.0 corrects in the thread headers and b4 0.15.2 does not.
The C034 card has the details. C032 is next on the same route and waits for a
reply from the original author or for 2026-11-25. The Batch 1 emails of
2026-11-18 had no reply by 2026-11-20.

## Check, 2026-11-22

C001, C017, C026, C027 and C029 are open with unchanged heads and no new
comments or reviews since 2026-11-18. Orb issue 17 (C028) and the C005 comment
have no reply. Mainline is still at v7.4-rc3.

The C034 thread has one new message: an automated review by `sashiko-bot` of
patch 2/2, sent 2026-11-20 at 20:17 UTC. It lists three potential issues: a
`queue_ptr` desync and stall on a reset of a stream that is not running
(rated High), a lock gap in `q6apm_dai_ioctl()` during reset (Medium) and
`snd_pcm_stop()` on a paused stream skipping the stop trigger (Medium). None
has been evaluated yet. No person has replied to the series.

Three items came out of the same day's work:

- Omarchy, now [C035](035-omarchy-first-run-masked-units.md):
  `install/user/first-run/enable-user-units.sh` fails first-run when one of
  its units is masked, so first-run repeats at every login. A one-commit fix
  is on a local branch. Not pushed and not submitted.
- Mesa, [C036](036-mesa-a740-mixed-version-hang.md): a host update to Mesa
  26.3.1 with the Steam guest driver at 26.2.4 hung the GPU on every game
  launch. Updating the guest driver to 26.3.1 fixed it. An upstream issue
  was drafted, and filed the next day as issue 16976.
- Luddite Voice OSD, no card: issue 1 on the maintainer's own repository asks for an
  evaluation of Voxtype 1.3.0 and the Parakeet engine.

## Check, 2026-11-23

C001, C017, C026 and C027 are open with unchanged heads and no comments or
reviews. Orb issue 17 (C028) and the C005 comment have no reply. The C034
thread on lore still holds four messages, the last being the `sashiko-bot`
review. Mesa issue 16976 (C036) was filed the same day and has no reply.

Omarchy PR 17977 (C029) has a new automated comment from 2026-11-22. It
reports that three model reviews found no code defect and that a fixture probe
failed on the base, passed at head `210fe19c` and failed with the detector
reverted. It asks for output from live hardware: a non-UEFI Qualcomm device
should report `aarch64` with the Qualcomm predicate exiting 1, and a UEFI
Snapdragon laptop should keep `aarch64-qualcomm` with exit 0. The Portal can
supply the non-UEFI half.

C035 was rechecked against `upstream/quattro` at `de35f241a`, 86 commits past
its base. `enable-user-units.sh` is unchanged and the branch merges cleanly.
Open issue 12515 reports the same repeat of first-run from a different cause,
a unit that does not exist, and is waiting on information from its reporter.
No pull request covered masked units, and the maintainer approved submission:
C035 is now PR 19944.

The PR 17977 hardware check was run on the Portal the same day at head
`210fe19c` with no fixture variables set: `uname -m` gives `aarch64`,
`/sys/firmware/efi` is absent, `omarchy-hw-platform` prints `aarch64` and
`omarchy-hw-aarch64-qualcomm` exits 1. The installed detector prints
`aarch64-qualcomm`. The device tree's first compatible string reads
`ayntec,odin2portal`, where the pull request text says `ayn,odin2portal`.
Both are accurate for their kernels: the ROCKNIX device tree in use on
2026-11-06 says `ayn,odin2portal`, and the mainline device tree in use since
2026-11-07 says `ayntec,odin2portal`. The comment calls the difference a
correction to the description, which overstates it.
The maintainer posted this output and the correction as a comment on PR 17977
the same day. The UEFI laptop half is still open.

Later the same day:

- PR 19944 (C035) duplicates open PR 19545, "Preserve explicitly masked user
  services during first run", opened 2026-11-20 by another contributor. The
  three searches run before submission did not find it. PR 19545 makes the
  same change through `LoadState`, updates `test/shell.d/first-run-test.sh`
  and has passed the project's automated review. Greptile and `omarchybot`
  both report that PR 19944 breaks that test at line 62. The maintainer
  closed PR 19944 the same day and posted the Portal's first-run log
  evidence on PR 19545.
- `omarchybot` answered the PR 17977 hardware output: it matches the expected
  non-UEFI result, and it does not count as verification because it comes from
  the pull request's author. A clarification on the compatible string was
  posted.
- The three `sashiko-bot` findings on C034 patch 2/2 were evaluated by code
  reading. See the C034 card.

## Check, 2026-11-25

One contribution has a new reply from a person. On Mesa issue 16976 (C036)
the freedreno maintainer Rob Clark asks whether the hang depends on
preemption (`msm.enable_preemption=0`) and suggests a wait-for-idle before
the raw magic register writes. The C036 card has the details. Neither test
has been run.

Nothing else changed since 2026-11-23. C001, C017, C026 and C027 have the
same heads and no comments or reviews. PR 17977 (C029) and PR 19545 (the
upstream fix that replaced C035) have no activity after the `omarchybot`
replies of 2026-11-23, and both still wait on their maintainers. Orb issue 17
(C028) and the C005 comment have no reply.

The C034 thread on lore still holds four messages. A lore search for
`q6apm-dai` since 2026-11-20 shows one new series that touches the same
file: "[PATCH v2 00/24] ASoC: qcom: AudioReach Active speaker protection for
WSA88xx" by Srinivas Kandagatla (2026-11-22), whose patch 11/24 adds S32_LE
format support to `q6apm-dai`. Its overlap with the C034 hunks has not been
read. Mainline moved to v7.4-rc4 on 2026-11-22.

Replies to the private outreach emails of 2026-11-18 are outside what this
check can read.

## Check, 2026-12-08

Confirmed through live GitHub and GitLab queries on 2026-12-08:

- **Merged:** [omacom/omarchy PR #17977](https://github.com/omacom/omarchy/pull/17977)
  ([C029](029-qualcomm-platform-needs-uefi.md)) merged on `2026-11-29T00:04:55Z`.
  Upstream [omacom/omarchy PR #21464](https://github.com/omacom/omarchy/pull/21464)
  (Qualcomm Hexagon NPU udev rule) merged on `2026-12-06T21:20:20Z` and was
  adopted on the Portal in `native/kernel/70-qualcomm-hexagon-npu.rules`.
- **Closed unmerged:** [SimonSchubert/omarchy-mobile PR #1](https://github.com/SimonSchubert/omarchy-mobile/pull/1)
  ([C001](001-bluetooth-bond-state.md)) was closed without merge on
  `2026-11-29T08:42:25Z` with zero comments or reviews.
- **Ready for review:** [omacom/omarchy-pkgs PR #2116](https://github.com/omacom/omarchy-pkgs/pull/2116)
  ([C026](026-nvim-repackage-build-tree.md)) moved out of draft (`draft: false`)
  and received a Greptile 5/5 review on `2026-12-05T23:44:54Z`.
- **Active upstream follow-ups:** [omacom/omarchy PR #19545](https://github.com/omacom/omarchy/pull/19545)
  (the upstream replacement for [C035](035-omarchy-first-run-masked-units.md))
  remains open; `omarchybot` resolved its `quattro` test conflict in
  `760d788c2643` on `2026-11-27` (last updated `2026-12-07`, 7 comments,
  2 reviews). [Mesa issue 16976](https://gitlab.freedesktop.org/mesa/mesa/-/work_items/16976)
  ([C036](036-mesa-a740-mixed-version-hang.md)) remains open (last updated
  `2026-11-26`, 3 notes).
- **Unchanged open items:** [C005](005-emacs-scoped-setup.md) (`omarchy-emacs#11`),
  [C017](017-keyboard-log-redaction.md) (`moarchy-keyboard#1`),
  [C027](027-controller-os-mode-grab-note.md) (`omarchy-controller-control#15`),
  and [C028](028-orb-dock-right-click.md) (`omarchy-plugin-orb#17`) remain open
  with no new replies.
- **New and updated fork work:**
  - [C037](037-omarchy-local-ai-qualcomm-sm8550.md): upstream `omacom/omarchy-local-ai`
    `master` moved to `7026cdfbdb21`. On `2026-12-08`, `omarchybot` posted
    **Recommend: Hold** on overlapping PR #203 because adding `48` to
    `RAM_CLASSES` broke video recommendations on 48 GB Strix Point machines and
    `_qualcomm_render_node` did not reject missing render nodes. Created fork
    `TechLuddite/omarchy-local-ai`, integrated Stage 1 and Stage 2 onto
    `portal-integration` (`186af8d073f7`, fork PRs #1, #2, and #3) while keeping
    `master` a pristine upstream mirror, and submitted Stage 2 companion
    [omacom/omarchy-local-ai Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233)
    (`feat/qualcomm-turnip-runtime` `e59bee7`, `691` engine checks and `20` unit
    tests passing, blocked on `#232` publishing the GHCR digest).
  - [C038](038-kernel-portal-fan-thermal-zones.md): cataloged the `H8` Portal
    DTB `pwm-fan` thermal-zone detachment (`901f3ffb03ec`); reviewed in
    [TechLuddite/linux PR #1](https://github.com/TechLuddite/linux/pull/1) and
    closed without merging into `portal/v7.4-rc4-clean-q6apm-v8` so
    `44d4158f1758` stays pinned as the pre-H8 rollback source.
  - [C039](039-kernel-sm8550-fastrpc-iova-limit.md): cataloged the mainline
    `drivers/misc/fastrpc.c` 32-bit CDSP IOVA limit and `SIGABRT` teardown leak
    observed during Hexagon v73 `HTP0` bring-up.
  - [C040](040-omarchy-local-ai-llamacpp-turnip-image.md): built and verified
    `images/llamacpp-turnip/Containerfile` (`llama.cpp v1.1.1` + Mesa `26.3.1`
    Turnip on `FROM scratch`, `113 MB`) in rootless Podman `6.2.1` on the
    Portal (`Vulkan0: Turnip Adreno 740`, `LFM2.5-8B-A1B-Q4_0` `15.46 tok/s`,
    `gemma-4-E4B-it-Q4_K_M` `6.91 tok/s`, `Qwen4-35B-A3B-UD-IQ1_S` `5.55 tok/s`,
    zero GPU faults in `dmesg`) and submitted Stage 1 upstream as
    [omacom/omarchy-local-ai PR #232](https://github.com/omacom/omarchy-local-ai/pull/232)
    (`a10556d`, Greptile `5/5`, `MERGEABLE`, zero overlap with PR #203).

- **Broad fork sync and overlap sweep (2026-12-08/2026-12-09):**
  - Fast-forwarded fork mirrors without force: `TechLuddite/omarchy` (`quattro` and `portal-integration` to `e828d50c0073`), `TechLuddite/omarchy-pkgs` (`master` to `b0ee83d7bce6`), `TechLuddite/distribution` (`next` to `a6baf9f9376e`), `TechLuddite/linux` (`master` to `b83b037f934e`, `v7.4-rc6` tagged), and `TechLuddite/mesa` (`main` to `65315b54f0d5`).
  - [C006](006-nvim-build-pin.md) scope `C006-PIN` is resolved upstream by `omacom/omarchy-pkgs` commit `8b982ff65a` (`2026-11-28`, pinning `_starter_commit=803bc181d7c0d6d5eeba9274d9be49b287294d99`). `C006-HOME` and `C006-META` remain unaddressed.
  - [C026](026-nvim-repackage-build-tree.md) (`omacom/omarchy-pkgs#2116`, head `ec35d5ae9f`) remains a live upstream defect (`package()` still reads `$XDG_CONFIG_HOME/nvim` and `$XDG_DATA_HOME/nvim`) but is now `mergeable=False` (`dirty`) after upstream commits `3e46068bb7` (`#4882`, adding `pkgbuilds/omarchy-nvim/test.sh` and `arch=('x86_64' 'aarch64')`) and `ce86c3a4d0` (`#4904`, `pkgrel=8`) touched both PR files.
  - Competing [omacom/omarchy-local-ai PR #203](https://github.com/omacom/omarchy-local-ai/pull/203) closed unmerged on `2026-12-08T19:40:10Z` after the `omarchybot` hold, leaving [PR #232](https://github.com/omacom/omarchy-local-ai/pull/232) ([C040](040-omarchy-local-ai-llamacpp-turnip-image.md)) and [Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233) ([C037](037-omarchy-local-ai-qualcomm-sm8550.md)) as the sole open Qualcomm Turnip PRs.
  - Upstream [omacom/omarchy PR #19545](https://github.com/omacom/omarchy/pull/19545) (replacement for [C035](035-omarchy-first-run-masked-units.md)) is now `mergeable=dirty` after four commits updated `enable-user-units.sh`. `AppLibrary.qml` ([C020](020-app-icon-fallback.md)) received 11 commits since `2026-10-20` and requires a fresh check against `e828d50c0073`.
  - `ROCKNIX/distribution` commit `caef20a647` (`2026-12-01`) dropped 136 lines of unused thermal-zone fan trip points from `qcs8550-ayn-common.dtsi`, aligning with [C038](038-kernel-portal-fan-thermal-zones.md); `qcs8550-ayn-odin2portal.dts` still lacks rear paddles ([C022](022-portal-rear-paddles.md)). Commit `90f1257977` (`2026-11-17`) added SM8550 deep-sleep patches worth reviewing for Portal suspend.
  - `tobi-try` (`1.10.1-3`) and `omazed` (`2.3.0-1`) still install no `LICENSE` file ([C023](023-package-license-files.md)). `tcballard/omarchy-plugin-orb` merged PR `#18` (`0.4.0`, `2026-11-23`) with desktop right-click fixes; Issue `#17` ([C028](028-orb-dock-right-click.md)) remains open with zero replies. Linux mainline (`v7.4-rc6`) has zero commits since `v7.4-rc4` touching `C030`, `C032`, `C034`, `C038`, or `C039` files.
  - Stock Omarchy's hardcoded `Friends List` window size (`460x800` in `default/hypr/apps/steam.lua:6`, overflowing the Portal's `1280x720` logical display) is already addressed by open upstream [omacom/omarchy PR #20847](https://github.com/omacom/omarchy/pull/20847) (`Cap oversized floating app window sizes to the monitor`, `mergeable_state=clean`, adding `o.capped_size(width, height)` in `default/hypr/helpers.lua`); no duplicate PR opened.

## Check, 2026-12-11

Full upstream review across all tracked repositories, open PRs/issues, unsubmitted backlog, and local Portal work. Structured record is in `upstream-review.json` under `readiness_check_20261211`.

### Live upstream HEADs checked (2026-12-11)

- `omacom/omarchy` `quattro` `dfd243718edfdef9ed68b83b43bc81b75a2f04ec`: [PR #20751](https://github.com/omacom/omarchy/pull/20751) partially fixed [C020](020-app-icon-fallback.md) (re-test needed); [PR #19545](https://github.com/omacom/omarchy/pull/19545) (C035 replacement) conflicting; [PR #20847](https://github.com/omacom/omarchy/pull/20847) open and mergeable.
- `omacom/omarchy-pkgs` `master` `62c1ec046efebdf40c9670cee6d783b270f2906c`: `omarchy-nvim` is `2026.9.21-8`; `#4886` deleted `test.sh` and `#4904` bumped `pkgrel=8`, leaving [PR #2116](https://github.com/omacom/omarchy-pkgs/pull/2116) ([C026](026-nvim-repackage-build-tree.md)) conflicting. `tobi-try` (`1.10.1-3`) and `omazed` (`2.3.0-1`) still omit `LICENSE` files ([C023](023-package-license-files.md)) with zero competing PRs.
- `SimonSchubert/omarchy-mobile` `main` `f37158316617192348419ab640747f3b1b4b8180`: 0 open PRs or issues; retired on the Portal.
- `scottjones/omarchy-emacs` `main` `83227d75fb6233a11544af319277ba68f9b4ed49`: [PR #15](https://github.com/scottjones/omarchy-emacs/pull/15) ("Render only the Emacs colors during setup", [C005](005-emacs-scoped-setup.md)) open since 2026-11-29 with 0 comments; [PR #11](https://github.com/scottjones/omarchy-emacs/pull/11) open; repository idle since August 2026.
- `perminder-klair/omarchy-controller-control` `master` `8e22bcba96f5554a141e6e8a1c9f688504ecd25a`: [PR #15](https://github.com/perminder-klair/omarchy-controller-control/pull/15) ([C027](027-controller-os-mode-grab-note.md)) open; [C019](019-controller-auxiliary-inputs.md) still live; idle since 2026-10-20.
- `ROCKNIX/distribution` `next` `b7ef96ea817590338a0acba54b03c9034e632650`: [C022](022-portal-rear-paddles.md) still missing in Portal DTS while InputPlumber already supports Portal + `gpio-keys-paddles`; [C038](038-kernel-portal-fan-thermal-zones.md) resolved in ROCKNIX by [PR #3708](https://github.com/ROCKNIX/distribution/pull/3708) (`caef20a647`, 2026-12-02); [C010](010-docker-kernel.md) still lacks `IP_NF_NAT`/`NFT_CT`.
- `peteonrails/voxtype` `dev` `2b5eca094089a4e02d8e496922467d1eb2e09194`: [PR #1188](https://github.com/peteonrails/voxtype/pull/1188) open and mergeable; zero competing PRs for [C042](042-voxtype-aarch64-vulkan-and-hexagon.md) graceful EOF worker shutdown, `aarch64` Vulkan worker, or Hexagon NPU offload.
- `omacom/omarchy-local-ai` `master` `08e6a0ca8b79a728e4573a06d23ac9c1239c088c`: [PR #232](https://github.com/omacom/omarchy-local-ai/pull/232) ([C040](040-omarchy-local-ai-llamacpp-turnip-image.md)) open and mergeable (Greptile 5/5); [Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233) ([C037](037-omarchy-local-ai-qualcomm-sm8550.md)) open and mergeable.
- `libsdl-org/SDL` `main` `4578269dbafef4b8bad41f42297d8516e5d1b223`: `SDL_gamepad_db.h` still has 0 Odin 2 / Portal entries ([C033](033-sdl-ayn-odin2-mapping.md)).
- `ammen99/wf-recorder` `master` `c5de47440e8e81c92befb696cb69819cdb3bfe8a`: open `#354` and `#347` touch whole-output capture; no fullscreen black-capture fix ([C011](011-fullscreen-capture.md)).
- `tcballard/omarchy-plugin-orb` `main` `9db04a1976b1d0dffbfc31cf35ac0f14106558e1`: [Issue #17](https://github.com/tcballard/omarchy-plugin-orb/issues/17) ([C028](028-orb-dock-right-click.md)) open with 0 comments.
- `SimonSchubert/moarchy-keyboard` `main` `1a4585d986b350b3fad533abfb1750f6873681fd`: [PR #1](https://github.com/SimonSchubert/moarchy-keyboard/pull/1) ([C017](017-keyboard-log-redaction.md)) open with 0 comments.
- `torvalds/linux` `master` `b83b037f934e`: [C032](032-kernel-portal-touch-orientation.md) (`0bb1ac263643`), [C031](031-kernel-ayn-odin2-gamepad.md) (`c1fc0ad9cc02`), and [C034](034-kernel-q6apm-dai-ack.md) (`a4bcae0a337e`) apply cleanly; [C030](030-kernel-htr3212-leds.md) (`4066a097f71d`) applies cleanly to `for-leds-next-new` (`c92d6666ffac`); [C039](039-kernel-sm8550-fastrpc-iova-limit.md) is unchanged in `drivers/misc/fastrpc.c`.

### Prioritized backlog and retirement candidates

- **Follow-up actions completed later on 2026-12-11:**
  - [C026](026-nvim-repackage-build-tree.md): rebased [omacom/omarchy-pkgs#2116](https://github.com/omacom/omarchy-pkgs/pull/2116) to `51f9a405` onto `master` `2724feb1` (dropping deleted `test.sh`, `pkgrel=9`, verified with positive/negative `makepkg --repackage` fixture runs); PR is now `MERGEABLE`.
  - [C023](023-package-license-files.md): audited all 158 MIT PKGBUILDs on `omacom/omarchy-pkgs` `master` `2724feb1` (with independent read-only Fable review filtering 7 false positives and 10 unverified build-system packages) and opened [omacom/omarchy-pkgs#5465](https://github.com/omacom/omarchy-pkgs/issues/5465) covering 24 verified MIT license gaps; local `tobi-try` (`e0d7c808`) and `omazed` (`f19fdc7e`) branches stay held pending maintainer direction.
  - [C042](042-voxtype-aarch64-vulkan-and-hexagon.md): split and submitted the physically verified EOF teardown fix (`50ba9773`, signed) as [peteonrails/voxtype#1228](https://github.com/peteonrails/voxtype/pull/1228) against `dev`; staged `feat/aarch64-vulkan-gguf-worker` (`f2868c8c`, signed) locally pending physical Portal testing.
- **Ready or near-ready never-submitted candidates:**
  1. [C042](042-voxtype-aarch64-vulkan-and-hexagon.md) (`peteonrails/voxtype`): physically test staged `aarch64` Vulkan GGUF worker (`f2868c8c`); Hexagon NPU offload waits on `#1188`.
  2. [C032](032-kernel-portal-touch-orientation.md) (`linux`): single DT touch-orientation fix (`0bb1ac263643`), applies cleanly to `b83b037f934e`.
  3. [C022](022-portal-rear-paddles.md) (`ROCKNIX/distribution`): Portal `gpio-keys-paddles` DTS addition, unblocked by existing InputPlumber support.
  4. [C038](038-kernel-portal-fan-thermal-zones.md) (`linux`): mainline `gpuss-0-thermal` `map0` split fix (ROCKNIX half resolved by PR #3708).
  5. Refresh/decision queue: [C020](020-app-icon-fallback.md) (re-test after PR #20751), [C006](006-nvim-build-pin.md) (`C006-HOME`/`C006-META`), [C019](019-controller-auxiliary-inputs.md), [C030](030-kernel-htr3212-leds.md), [C031](031-kernel-ayn-odin2-gamepad.md), [C033](033-sdl-ayn-odin2-mapping.md), plus research cards ([C010](010-docker-kernel.md), [C011](011-fullscreen-capture.md), [C012](012-theme-license-notices.md), [C039](039-kernel-sm8550-fastrpc-iova-limit.md), [C041](041-superwhisper-adreno740-turnip-asr.md)).
- **Retirement candidates:** [C004](004-chromium-host-paths.md) (no supported upstream reproducer) and [C007](007-mobile-dialog-size.md), [C013](013-selectable-keyboard-hooks.md), [C015](015-responsive-app-drawer.md), [C016](016-overview-window-previews.md) (`SimonSchubert/omarchy-mobile` is retired on the Portal).

### Uncataloged upstream bugs discovered in local code

Seven additional upstream defects identified during the 2026-12-11 audit have no card numbers yet:

1. **`omacom/omarchy` Bluetooth `trusted`-only bug:** `Model.js:113` and `Panel.qml:193,285` rely on `trusted` rather than distinguishing pairing/saved bond state (re-homed from retired [C001](001-bluetooth-bond-state.md)).
2. **`omacom/omarchy` `power-profiles-daemon` `placeholder` driver guard:** `bin/omarchy-powerprofiles-list:11-17` does not filter out or guard against the `placeholder` driver (backlog `H12`).
3. **`ggml-org/llama.cpp` `GGML_NATIVE=ON` ARM/GCC 16 CMake probe bug:** `ggml/src/ggml-cpu/CMakeLists.txt:153-173` produces invalid `-mcpu=native+dotprod` concatenation on big.LITTLE ARM cores.
4. **`linux` SM8550 ADSP FastRPC missing `memory-region` and `qcom,vmids`:** `arch/arm64/boot/dts/qcom/sm8550.dtsi:3202-3245` omits the ADSP FastRPC properties present on `hamoa.dtsi` (blocks `hexagonrpcd` / ADSP sensor bring-up in backlog `H7`).
5. **`linux` SM8550 deep-sleep and WCD938x DMIC gaps:** 3 missing SM8550 deep-sleep patches (`gcc-sm8550.c` `pcie_0_gdsc`, `lpass-macro`, `drivers/soundwire/qcom.c`) and missing WCD938x 8 DMIC DAPM input routes (`wcd938x.c`).
6. **`omacom/omarchy-pkgs` `bitwarden` ARM64 Wayland launch:** `pkgbuilds/bitwarden/PKGBUILD:25-31`.
7. **`ROCKNIX/distribution` HV Haptics `-Wformat` missing argument:** `1000-add-qcom-haptics-driver.patch:5721` omits the `, rc` format argument.

## Check, 2026-12-23

Full card-by-card audit across all tracked repositories, open PRs and issues, mainline Linux `v7.4` and the `7.5` merge window, and live state on the updated reference Portal (`omarchy-dev 4.6.0.r9575.ga94a472-1`).

### Resolved or merged upstream

- **[C034](034-kernel-q6apm-dai-ack.md) (`Linux` `q6apm-dai`):** Merged in mainline Linux (`torvalds/linux` `master`, Linux 7.5 merge window) as `a81d29df131f` (`Cc: stable@vger.kernel.org`) and `164041af6c`, merged by Mark Brown in `0fe506c81cc4` (`2026-11-26T20:06:44Z`).
- **[C039](039-kernel-sm8550-fastrpc-iova-limit.md) (`Linux` FastRPC, abort-path leak half):** Resolved upstream in Linux `v7.4` final by `28b1f55cba43` ("misc: fastrpc: fix context leak and hang on signal-interrupted invoke", `2026-11-27`, `Cc: stable@kernel.org`, plus companion fixes `f116b72023`, `5cb8f2410b`, `e8ac43ce9e`, `d2aa638ce2`). Only the 32-bit CDSP IOVA limit (`default_soc_data` `dma_addr_bits_cdsp = 32` for SM8550) remains open.
- **[C020](020-app-icon-fallback.md) (`omacom/omarchy` AppLibrary):** Resolved upstream by [PR #20751](https://github.com/omacom/omarchy/pull/20751) (merged `2026-11-29`). Verified on `quattro` (`d5d5415288a3`) and the live Portal (`omarchy-dev 4.6.0.r9575.ga94a472-1`): `AppLibrary.qml` indexes `*/mimetypes/application-x-executable.png`, themed Papercraft and Arcade `application-x-executable.svg.tpl` icons ship under `/usr/share/omarchy/icons/`, and `iconSource()` resolves `indexedUrl("application-x-executable") || Quickshell.iconPath("application-x-executable", true)`.
- **[C021](021-qt-color-overlap.md) (`omacom/omarchy` Qt 6.12 palette):** Resolved for the Portal (`#14553` and `#14845` merged, `#15265` closed `2026-10-18`, `#14597` open only for cloned built-in plugins; stock Omarchy runs clean on Qt 6.12 without `fix-qt-color.py`).

### Live upstream HEADs and open items checked (2026-12-23)

- `torvalds/linux` `master` `86d355d34e65` (`v7.4` tagged, `7.5` merge window open): [C032](032-kernel-portal-touch-orientation.md) (`qcs8550-ayntec-odin2portal.dts:80-81`), [C038](038-kernel-portal-fan-thermal-zones.md) (`qcs8550-ayntec-common.dtsi:329-653`), [C030](030-kernel-htr3212-leds.md), [C031](031-kernel-ayn-odin2-gamepad.md), and the 32-bit SM8550 IOVA limit in [C039](039-kernel-sm8550-fastrpc-iova-limit.md) remain live.
- `omacom/omarchy` `quattro` `d5d5415288a3`: [PR #19545](https://github.com/omacom/omarchy/pull/19545) ([C035](035-omarchy-first-run-masked-units.md) replacement) remains open and `CONFLICTING` (`enable-user-units.sh` still does not skip masked units). [PR #20847](https://github.com/omacom/omarchy/pull/20847) (capping oversized floating window sizes such as Steam Friends List `460x800` and LocalSend `1100x700` on `1280x720` displays) was closed unmerged on `2026-12-22T23:29:23Z` ("Closing to reset Oligarchy work items and start fresh"), leaving that defect unaddressed again. Commit `f36fc3107` (`#24141`) deferred the Superwhisper migration ([C041](041-superwhisper-adreno740-turnip-asr.md)).
- `omacom/omarchy-pkgs` `master` `dba5718a514a`: [PR #2116](https://github.com/omacom/omarchy-pkgs/pull/2116) ([C026](026-nvim-repackage-build-tree.md)) remains open and `MERGEABLE` (`omarchy-nvim` `package()` still reads `$XDG_CONFIG_HOME/nvim` and `$XDG_DATA_HOME/nvim`; `C006-HOME` and `C006-META` remain open). [Issue #5465](https://github.com/omacom/omarchy-pkgs/issues/5465) ([C023](023-package-license-files.md)) remains open with 0 comments (`tobi-try 1.10.1-3` and `omazed 2.3.1-1` still install no `LICENSE` file).
- `omacom/omarchy-local-ai` `master` `44cb429c088c` (+49 commits since `4325c69`, updating `llama.cpp` to `b13636` and switching default text recommendations to Muse Glimmer): `dhh` closed both [PR #232](https://github.com/omacom/omarchy-local-ai/pull/232) ([C040](040-omarchy-local-ai-llamacpp-turnip-image.md)) and [Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233) ([C037](037-omarchy-local-ai-qualcomm-sm8550.md)) unmerged on `2026-12-24T05:22Z`. `dhh` noted that `#233` had only ~50-token prompts from one handheld with an unpublished image and WIP status (welcoming a new PR with `tools/bench` results from a Snapdragon X2 Elite laptop), and asked that any returning `#232` pin the Mesa version explicitly rather than floating Fedora Rawhide.
- **Retired (2026-12-23, maintainer approved):** [C004](004-chromium-host-paths.md), [C007](007-mobile-dialog-size.md), [C013](013-selectable-keyboard-hooks.md), [C015](015-responsive-app-drawer.md), and [C016](016-overview-window-previews.md) (`omarchy-mobile` retired on the Portal).

## Submission and updates, 2026-12-25

- **[C032](032-kernel-portal-touch-orientation.md) submitted to Linux mailing lists:** Rebased onto `v7.4` with `Cc: stable@vger.kernel.org`, compiled and decompiled `qcs8550-ayntec-odin2portal.dtb` with `dtc`, verified zero overlap across `v7.4`, `torvalds/linux` `master` (`a79543c10b20`), `qcom/linux` `arm64-for-7.5` (`457855803966`), `qcom/for-next` (`fe13a9e3e62e`), and `lore.kernel.org/all/`, signed off on `TechLuddite/linux` `upstream/portal-touch-orientation-v3-signed` (`95bed82c618c`), and sent via `git send-email --suppress-cc=bodycc` at `2026-12-26 01:07 UTC`. Verified live on `linux-arm-msm`: <https://lore.kernel.org/linux-arm-msm/LV5PR84MB4026E59F60C5868BF643E485A724A@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/>. Aaron Kling replied at `2026-12-26 02:44 UTC` explaining AOSP `inputflinger` vs `drm_hwcomposer`, asking maintainers for the expected kernel DT standard, and noting any change should cover all QCS8550 AYN and Retroid Pocket boards consistently.
- **[C042](042-voxtype-aarch64-vulkan-and-hexagon.md) Split PR 1 landed in Voxtype `v1.4.1`:** Pete Jackson pulled the EOF worker shutdown fix from [peteonrails/voxtype#1228](https://github.com/peteonrails/voxtype/pull/1228) into `v1.4.1` via `#1253` (`2026-12-25T22:10:34Z`).
- **[C023](023-package-license-files.md) confirmed by `omarchybot`:** On [omacom/omarchy-pkgs#5465](https://github.com/omacom/omarchy-pkgs/issues/5465), `omarchybot` posted **Status: Confirmed** (`2026-12-25T12:00:54Z`) across all 24 recipes (26 edge package names) and asked maintainers whether contributors can start with per-package fixes (option 2).
- **[C038](038-kernel-portal-fan-thermal-zones.md) mainline `gpuss-0-thermal` GPU cooling-map fix submitted:** Extracted the `qcs8550-ayntec-common.dtsi` `map0` collision fix (`map0..7` -> `map-active0..7`, preserving `sm8550.dtsi`'s `<&gpu>` `map0` across all 5 AYN/Retroid QCS8550 boards, `Fixes: 60df2a3676cd`, `Cc: stable@vger.kernel.org`), verified with before/after `dtc` compile+decompile on all 5 DTBs and `checkpatch --strict`, signed off on `TechLuddite/linux` `upstream/ayntec-gpuss-cooling-map-v1-signed` (`70bb5b44c60a`), and sent via `git send-email --suppress-cc=bodycc` at `2026-12-26 07:17 UTC`. Verified live on `linux-arm-msm`: <https://lore.kernel.org/linux-arm-msm/LV5PR84MB4026C30959A93567A65D3C80A724A@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/>.
- **[C043](043-omarchy-powerprofiles-placeholder.md) submitted to `omacom/omarchy`:** Promoted uncataloged item #2 (`H12` `power-profiles-daemon` `placeholder` driver guard) to [C043](043-omarchy-powerprofiles-placeholder.md), verified with Omarchy unit/QML tests plus live desktop and Portal captures (`ba37a01c0`), opened [omacom/omarchy#24739](https://github.com/omacom/omarchy/pull/24739) (ready for review, `MERGEABLE`, before/after Portal screenshots attached, independently verified by `a-polle` across 5 Intel machines), and pushed follow-up `b4bb93949` resolving Greptile's P2 daemon-failure propagation finding. At `2026-12-26 04:04 UTC`, `omarchybot` posted **Recommend: Merge** after pushing polish commits `88076dcd7` and `16d96dd31` and verifying on ISO workers with 7/7 CI checks green.
- **Lore checks for [C030](030-kernel-htr3212-leds.md) and [C031](031-kernel-ayn-odin2-gamepad.md):** Confirmed Jun Yan posted active `v2` `is31fl32xx` series on `2026-12-19` and `2026-12-22` (hold C030 until they settle), and confirmed Aaron Kling's `[PATCH] arm64: dts: qcom: qcs8550-ayntec-common: Enable macro keys` (`2026-12-24 08:07 UTC`, Message-ID `20261224-qcs8550-ayn-macro-keys-v1-1-675775c75940@gmail.com`) adds `key-m1`/`key-m2` (`gpio57`/`gpio58`) under `gpio-keys` (settling C031's grip-placement question).
- **Overlap checks on remaining uncataloged items (2026-12-25):** Confirmed uncataloged item #1 (`omacom/omarchy` Bluetooth `trusted`-only bug) is already covered by open PRs `#7880`, `#16014`, and `#23582`; item #3 (`ggml-org/llama.cpp` `-mcpu=native` ARM extensions) is covered by open PR `#35050`; oversized floating window rules (after `#20847` closed) are covered by open PRs `#16340` and `#23860`; and item #6 (`omacom/omarchy-pkgs` `bitwarden`) has open `#1934` touching `pkgbuilds/bitwarden/PKGBUILD` (whose X11 launcher intentionally matches Arch's `x86_64` package). No duplicate PRs opened. Remaining uncataloged actionable items with no competing upstream PR: Linux `sm8550.dtsi` ADSP FastRPC missing `memory-region`/`qcom,vmids` (backlog `H7`), Linux SM8550 deep-sleep and WCD938x 8-DMIC routes, and `ROCKNIX/distribution` HV Haptics `-Wformat` missing `, rc` at line `5721` (requires compiled `.img.gz`/`.tar` artifacts).
- `peteonrails/voxtype` `dev` `2b5eca094089` and `rc/1.4.0` `0d81800abf38` (+426 commits): [PR #1228](https://github.com/peteonrails/voxtype/pull/1228) landed in `v1.4.1` via `#1253` (`2026-12-25`); [Draft PR #1250](https://github.com/peteonrails/voxtype/pull/1250) ([C042](042-voxtype-aarch64-vulkan-and-hexagon.md)) remains open and `MERGEABLE` (`#1188` remains open with a note on GigaAM v4 load breakage in `transcribe.cpp 0.5.2`). Upstream `v1.4.0+` merged in-process `native-engine` (`voxasr`), making `voxtype-gguf-worker` legacy (`VOXTYPE_RUNTIME=legacy`) by default while `Dockerfile.aarch64-onnx` still builds a CPU-only worker. Re-evaluate `#1250` and staged `feat/aarch64-vulkan-gguf-worker` (`f2868c8c`) against `v1.4.1` before investing more work in the legacy worker path.
- `ROCKNIX/distribution` `next` `6e1b1bf4d3a4`: [C022](022-portal-rear-paddles.md) (Portal DTS rear paddles) and [C010](010-docker-kernel.md) (`CONFIG_NFT_CT` unset) remain open upstream, though the Portal itself moved off the ROCKNIX kernel to mainline Linux on 2026-11-07.
- Unchanged open items: [C005](005-emacs-scoped-setup.md) (`scottjones/omarchy-emacs#15` still draft, `#11` open, repo idle since August 2026), [C017](017-keyboard-log-redaction.md) (`moarchy-keyboard#1` open and `MERGEABLE`, Portal replaced it with `Luddite-OSK`), [C027](027-controller-os-mode-grab-note.md) (`omarchy-controller-control#15` open and `MERGEABLE`, repo idle since October 2026), [C028](028-orb-dock-right-click.md) (`omarchy-plugin-orb#17` open with 0 comments, Portal updated to Orb `0.4.0` with dock visibility off), [C033](033-sdl-ayn-odin2-mapping.md) (still 0 Odin 2 entries in `SDL_gamepad_db.h` at `1c9049e0e89b`), [C036](036-mesa-a740-mixed-version-hang.md) (Mesa issue `16976` open, 3 notes, last updated `2026-11-26`), and [C011](011-fullscreen-capture.md) (`wf-recorder` `808f22e215e6` still has no fullscreen black-capture fix).

## Readiness audit, 2026-11-12

Four read-only audits covered C005, C030, C031 with C032, and C034. Each card has a "Readiness
audit, 2026-11-12" section, and the structured record is in
`upstream-review.json` under `readiness_audit_20261112`. No upstream
submission was made.

C005 is still a defect on upstream `main`, and a candidate patch is on the
`TechLuddite/omarchy-emacs` fork, tested on the Portal on 2026-11-12. C030 is
overlapped by Jun Yan's v8 series and needs a rebase and a reduction to four
patches after a hand check of lore. C031's latest candidate is v5, and its
face-button codes are an open question with the maintainer. C032 has a
postable single patch on the Linux fork, to be sent on its own as a v7.4-rc
fix. C034 has a v2 on the Linux fork that removes a signedness bug in the
first revision, and it has not yet been run on hardware.

The lore, patchwork and kernel.org Git web pages refused automated access, so
the mailing list overlap checks for the kernel cards remain a hand check.

## Patches

[patches/](patches/) holds the exported patches that cards link to. Each card
names the base revision its patch applies to.

## Adding or updating a card

1. Check the owning project's current default branch, open issues and PRs, and
   record the revision you checked.
2. Keep one change per card. Retain original notices, include a small
   reproducer, and separate synthetic fixtures from physical results on the
   Portal.
3. Add the issue or PR link to the card and to this table once it exists.

Cards hold source links and summarized results. Raw logs, screenshots, device
dumps, keys and recovery images are not published.
