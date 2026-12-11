# AYN Odin 2 Portal hardware acceptance

This page records, for each hardware area of the AYN Odin 2 Portal, the
acceptance criteria and the latest recorded result under the current kernel,
firmware and Omarchy session. Since 2026-11-07 the installed kernel is
mainline Linux from `TechLuddite/linux` (see
[mainline-kernel.md](mainline-kernel.md)): 7.4-rc1 until 2026-11-23, then
7.4-rc4. On 7.4-rc4 a game session, touch, speakers, gamepad, ring LEDs,
rumble, sleep, resume, cold boot and the onboard microphone were confirmed on the device on 2026-11-23
([boot-recovery.md](boot-recovery.md)). Other results below that name 7.4-rc1
have not been repeated on 7.4-rc4. Results dated earlier were recorded
on the ROCKNIX 7.2 V3 kernel. Native Omarchy boots from internal UFS with
hardware GPU rendering, upright landscape display, working touch, Wi-Fi,
Bluetooth input, onboard microphone, speaker playback, rumble, gamepad and rear
paddles. Sleep and cold power-cycle are accepted on mainline. Slot-B recovery,
headset microphone, charging, docks and several sensors remain open.

## How to read the status column

- **accepted (date)**: a physical observation on this device meets the criteria
  as far as the cited record states.
- **partial**: some criteria pass. The remainder is named.
- **open**: work has started or a candidate exists, with no passing physical result.
- **untested**: no physical test is recorded. Enumeration alone counts as untested.

Upstream code or a distribution's support claim establishes a candidate only.
Record versions, physical observations, logs and limits using the SeeFix
method. Keep raw captures out of the repository.

## Acceptance table

| Hardware or behavior | Candidate prior art | Acceptance on this device | Status (latest record) |
|---|---|---|---|
| Boot and recovery | ROCKNIX ABL, Renegade/Armbian boot images | Cold boot, warm reboot and shutdown. Internal boot without removable media. Repeatable bootloader/recovery entry | partial: internal UFS boot works and slot A is marked successful (2026-10-12). Warm reboot passes with the V3 image (2026-10-13), and the updated system passes a normal reboot (2026-10-19). A RAM recovery image boots without flash writes (2026-10-19). Mainline 7.4-rc1 installed, normal reboot and menu shutdown with cold power-on accepted (2026-11-07). The Landlock rebuild `7.4.0-rc1-ll-portal-clean+` boots on a normal reboot, and its combined physical check was confirmed on the device (2026-11-08, [mainline kernel](mainline-kernel.md)). Slot-B acceptance open. [Recovery](boot-recovery.md) |
| CPU and memory | SM8550 kernel config/DT, qcom cpufreq | All expected cores/RAM, frequency changes and stable sustained operation | partial: eight CPUs and about 15 GiB usable RAM visible (2026-10-12). CPU policy ceilings change through the Hardware plugin presets (2026-10-21). Sustained stability not accepted: CPU read 94.7 to 96.3 °C under a sustained game load with the fan at 100% (2026-10-21). |
| UFS | ufshcd-qcom and board DT | Correct capacity/GPT/4 KiB sector handling. Boot/root reads and writes. Clean reboot after filesystem sync | accepted (2026-10-12): GPT updates, 4 KiB-sector ESP repair, root on sda18 and ESP on sda17, warm reboots after sync. [Recovery](boot-recovery.md) |
| GPU | msm DRM, Freedreno OpenGL, Turnip Vulkan | Hardware renderer rather than llvmpipe. Hyprland acceleration. EGL/Vulkan applications, artifacts and GPU-reset checks | partial: Freedreno FD740 EGL and Turnip Adreno 740 Vulkan report hardware rendering (2026-10-12). Games render through Turnip (2026-10-13). Repeated Adreno faults in one prior boot remain unattributed (2026-10-14). GPU-reset and sustained checks open. |
| Internal display and brightness | Portal Chipone ICNA3512 panel and its supplies | Actual panel mode/orientation, brightness range, screen blank/unblank and readable landscape UI. Use the Portal DTB | partial: upright landscape at display transform 1 (2026-10-12), scale 1.5 recorded 2026-10-14. Brightness range and blank/unblank not separately recorded. |
| Touchscreen | Portal FocalTech FT5426 node/driver | All corners/edges, multitouch, gestures and keyboard with scaling/rotation applied | partial: touch transform 1, gestures and keyboard dismissal confirmed on the device (2026-10-12). Left-edge OSK dismissal swipe confirmed again (2026-11-06). Mainline: touch lands correctly with the unchanged transform after removing the DT's touch pre-rotation (confirmed on the device, 2026-11-07, [C032](upstream-prs/032-kernel-portal-touch-orientation.md)). All-corner and multitouch checks not separately recorded. |
| Gamepad | RSInput/AYN MCU, InputPlumber/SDL mappings | Buttons, d-pad, sticks, clicks and analog triggers. Calibration/dead zones. Games and desktop navigation | partial: controller test build core tests T1 to T6 (pointer, drag, scroll, buttons, mode ownership, profiles) passed on the device (2026-10-18). After the udev classification fix, controller input reaches Steam games (2026-10-18). Mainline draft driver (C031): all 16 buttons, 6 axes and both grips captured, X/Y now labelled correctly in SDL and Steam (2026-11-07). Sustained play and calibration open. [Classification](gamepad-classification.md) |
| Rear M1/M2 | Portal board/MCU and InputPlumber mappings | Separate events and chosen action mapping. No duplicate input | accepted (2026-10-14): left/right paddles are GPIO57/58, active low, exposed by a userspace bridge with no boot/DTB change. Paddle mode cycle confirmed on the device. On mainline the paddles come through the gamepad driver and are relayed to the same paddle device. Mode switching and right-paddle dictation confirmed on the device (2026-11-07, backlog D11). Sustained use open. |
| Power and volume keys | PMIC keys, userspace policy | Correct press/hold behavior. Volume/OSD. Usable recovery combinations | untested: keys enumerate (2026-10-12). The running DTB advertises only volume-up on gpio-keys. |
| Haptics | Qualcomm haptics/RSInput force feedback | Requested effects, stop behavior and no stuck rumble | partial: on mainline 7.4-rc1 a 400 ms rumble was felt on the device with the carried qcom-hv-haptics driver (2026-11-07). The driver logs "poll HPWR_DISABLED failed after stopped play". Effect range and stop behavior not separately tested. [Mainline kernel](mainline-kernel.md) |
| LEDs | Portal HEROIC HTR3212 and board multicolor nodes | Power/charge indication and stick/side lighting. Brightness and off state | partial: stick RGB is set by the Hardware plugin with off-first writes. Software readback settles across 12 brightness levels (2026-10-21). Theme following confirmed on the device (2026-10-22). Mainline `is31fl32xx` driver (C030): per-side colour correct, current doubled versus the carried driver, rings off during sleep (2026-11-07). Power/charge indication open. |
| Fan and thermals | pwm-fan, thermal cooling maps | Fan responds to load/temperature. Stable automatic control and safe thermal throttling | partial: Hardware plugin Auto/Manual/Max fan control with 85 °C full-speed fallback installed (2026-10-20). About 6550 RPM read back at 100% (2026-10-21). On mainline 7.4-rc4, detaching `pwm-fan` from the four thermal zones in `portal/v7.4-rc4-clean-q6apm-v8-fan` (`901f3ffb03ec`) restored helper ownership (`fan_owner: "helper"`), physical Auto/Manual/Max control up to PWM 255 (~6367 RPM), and `gpuss-0-thermal` GPU passive throttling while keeping CPU 90/95/110 °C trips (2026-12-06, backlog H8). Sustained thermal acceptance open. |
| Wi-Fi | ath12k WCN7850 and board firmware | Scan/connect/reconnect, throughput, correct device identity. Reconnect after sleep | accepted for connect and HTTPS (2026-10-12). Reconnects after sleep without a tap, but only 16 to 26 s after resume (2026-11-07, backlog H9). Throughput untested. [Access](access.md) |
| Bluetooth | QCA firmware and board identity fixes | Pair/reconnect, controller and audio profiles. Unique address preserved | partial: Basilisk mouse and ThinkPad keyboard/TrackPoint pair and work (2026-10-12). Fast mouse reconnect and keyboard recovery after restart confirmed on the device (2026-10-15). Clean initial keyboard connection, audio and controller profiles open. A pairing agent is needed for release. [Bluetooth](bluetooth.md) |
| Speakers and headphone jack | Qualcomm AudioReach/LPASS, AW amps, UCM | Left/right channels, volume, jack routing, mute and no pops after reboot/resume | partial: on mainline 7.4-rc1 browser audio plays through the speakers, confirmed on the device (2026-11-07). The aw88166 amps log PLL lock failures at boot only. A q6apm DSP wedge during Proton audio is fixed in the installed `q6apm-dai.ko` (2026-11-09, backlog H10). Left/right channels, volume range, headphone jack and pops after resume not separately tested. [Mainline kernel](mainline-kernel.md) |
| Internal microphone | Codec/audio UCM and DSP firmware | Actual onboard speech recording and dictation. Distinguish codec digital/LPASS candidates from the headphone-jack ADC2 route. Source enumeration and startup noise do not count | accepted (2026-10-16): DMIC3/SWR_MIC7 route on the V3 image, normal onboard use confirmed on the device. On mainline candidate B, speech recorded and heard clearly on playback (2026-11-07). Intermittent noise/cutoff cause open. [Dictation](dictation.md), [candidate 008](upstream-prs/008-portal-microphone.md) |
| 3.5 mm headset microphone | WCD938x ADC2, jack detection and AYN headset UCM | With an actual headset microphone: insertion detects headphone and mic, selects headset capture, records recognizable speech, preserves headphone playback, and unplugging restores the onboard source | untested. Onboard results do not establish a headset pass. |
| USB device/host roles | DWC3/QCOM, gadget networking | PC connection, recovery access, host devices, role changes and disconnect handling | partial: USB ECM, HTTP and SSH device role work (2026-10-12). USB root maintenance reachable (2026-10-13). A USB keyboard and mouse worked as fallback input (2026-10-13). Role changes and disconnect handling not recorded. [Access](access.md) |
| Battery and charging | PMIC GLINK, UCSI/power supply | Accurate charge state, percentage and charging current. USB-C negotiation. Powered-off charging | untested: battery telemetry is exposed (2026-10-20). Charge-threshold files read 0/0 and do not establish charge control. |
| Sleep and wake | Mainline s2idle, `native/sleep/` helpers | Repeated wake cycles with UFS/GPU/Wi-Fi/audio/input intact. Measured drain. Distinguish true sleep from screen-off | partial: s2idle on mainline 7.4-rc1 accepted over five wake cycles on the device. Display, touch and controls return, and LEDs are off while asleep (2026-11-07). Immediate wakes after load fixed by disabling tsens wakeup with `62-odin2-tsens-no-wake.rules`, confirmed at boot (2026-11-08). Measured drain (2026-11-09, from the journal): about 15% over one 6.0 h s2idle period, about 2.5% per hour. Wi-Fi return time (H9) open. [Helpers](../native/sleep/README.md) |
| USB-C DisplayPort and dock outputs | msm/gpio SBU mux and actual attached dock | Plug/unplug, boot docked, external modes/audio and return to internal display. Original Odin 2 HDMI bridge assumptions need separate confirmation | untested |
| Motion sensors and rotation | `Odin2-Portal-Hardware` Hyprland `eval` rotation (`PR #4`), `iio-sensor-proxy` + `libssc` + `linux-msm/hexagonrpc` (matching `omarchy-pkgs` `microsoft-surface-pro-11-sensors`) | Identify actual sensors. Events and explicit manual/auto rotation behavior | partial (2026-12-11): manual 4-way screen and touch rotation (`0°`/`90°`/`180°`/`270°`, Hyprland `transform` `1`/`0`/`3`/`2` via `hyprctl eval` updating both `DSI-1` and `input.touchdevice.transform`) verified live on `odin2` (`Odin2-Portal-Hardware` `b037f70`). Hardware IMU confirmed in `/dev/disk/by-partlabel/persist` (`sensors/sensors_list.txt`: `accel`, `gyro`, `mag`, `gravity`, `device_orient`, `game_rv`, `rotv`, 393 registry entries; `adsps.jsn` defines `msm/adsp/sensor_pd`). Auto-rotation is blocked: starting `hexagonrpcd -f /dev/fastrpc-adsp -d adsp -s` triggered an immediate hard SoC reset before journal/pstore flush. `sm8550.dtsi` lacks `memory-region` and `qcom,vmids` on its ADSP `fastrpc` node (present in `hamoa.dtsi` for X1E). |
| Video decode/encode | Qualcomm Iris and userspace support | Supported codecs with actual hardware acceleration, playback and recording | open: mpv plays with software decoding (2026-10-13). A synthetic Iris NV12 hardware encode segfaulted (2026-10-19). |
| microSD reader | SDHCI board support | Defer until a card is available. Lack of media does not count as a pass | untested |
| Optional peripherals | Exact model inventory | Add fingerprint/camera tests only if the physical variant has them | untested: no variant inventory recorded. |
| Omarchy usability | omarchy-mobile, SeeFix controls | Launcher, settings, keyboard, lock/unlock, touch/gamepad navigation, themes, external keyboard and terminal access | partial: stock Omarchy desktop since the mobile presentation retirement (2026-10-19). Passwordless theme switching confirmed on the device (2026-10-14). The on-screen keyboard could not be opened at a root password prompt (2026-10-13), still open. [Controls checklist](controls-acceptance.md) |
| Updates and rollback | Pacman kernel/BSP packaging | Kernel/modules/DTB/firmware stay compatible. Regenerate boot image/checksum. Reboot after update. Usable recovery after failure | partial: ARM development update installed with boot and 12 GPT regions unchanged, normal reboot passes (2026-10-19). Ordinary updater remains guarded. Restore from a captured image untested. |

## Order of work

Boot/UFS, display/GPU/touch and USB access came first. Network, audio, input
and thermal/power followed. Sleep, docks and update recovery need separate
acceptance before hardware support is called complete. Open engineering items
are tracked in the [backlog](backlog.md). Physical checks for controls are in
[controls-acceptance.md](controls-acceptance.md).

## Related application results

Application and game results do not extend hardware acceptance. Steam games
render through FEX and Turnip, recorded 2026-10-13 in [steam.md](steam.md).
Primary app fixtures are in [primary-apps.md](primary-apps.md). OBS capture is
verified for the desktop only (2026-10-13).
