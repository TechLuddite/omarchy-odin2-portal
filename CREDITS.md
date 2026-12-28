# Credits

This port is mostly other people's work, adapted to one device. Upstream
copyright and license notices stay with every reused file.
[sources.json](sources.json) records the exact revisions and files inspected,
and [LICENSE](LICENSE) lists the files under licenses other than MIT.

## Code and configuration this project ships or adapts

| Project and people | What this port uses |
| --- | --- |
| [Omarchy](https://github.com/omacom/omarchy), David Heinemeier Hansson and contributors | The desktop, shell, UI kit, themes, bindings and dictation workflow. The Portal QML plugins use the stock UI kit without copying it. |
| Linux kernel contributors, Teguh Sobirin and Philippe Simons | The mainline kernel and AYN device trees the Portal has run since 2026-11-07. [TechLuddite/linux](https://github.com/TechLuddite/linux) adds draft drivers reworked from the out-of-tree gamepad, LED and haptics drivers. |
| [ROCKNIX distribution](https://github.com/ROCKNIX/distribution) and [ABL](https://github.com/ROCKNIX/abl), ROCKNIX contributors | The earlier SM8550 kernel, Portal device tree, firmware packaging and the Linux-capable bootloader. |
| [AYN ALSA UCM](https://github.com/AYNTechnologies/alsa-ucm-conf), Teguh Sobirin and AYN contributors | Speaker, headphone and headset routes. `native/odin-capture.conf` adapts the headset profile under BSD-3-Clause ([licenses/alsa-ucm-conf-LICENSE](licenses/alsa-ucm-conf-LICENSE)). |
| [Pocknix](https://github.com/shuuri-labs/pocknix-os), Shuuri Labs and Luke Johnson | The WCD938x DMIC input fix and the DMIC3/SWR_MIC7 route behind the onboard microphone, the native ARM64 Steam layout and the FEX guest mount and Turnip overlay. The Steam glue keeps GPL-2.0-or-later ([licenses/pocknix-GPL-2.0.txt](licenses/pocknix-GPL-2.0.txt)). |
| Simon Schubert and contributors: [omarchy-mobile](https://github.com/SimonSchubert/omarchy-mobile), [moarchy](https://github.com/SimonSchubert/moarchy), [moarchy-keyboard](https://github.com/SimonSchubert/moarchy-keyboard), [Omalauncher](https://github.com/SimonSchubert/omalauncher), [omarchy-widgets](https://github.com/SimonSchubert/omarchy-widgets) | ARM userspace recipes, the on-screen keyboard, and the touch gestures that `native/touch/` adapts under MIT ([native/touch/LICENSE](native/touch/LICENSE)). |
| [Controller Control](https://github.com/perminder-klair/omarchy-controller-control), Parminder Klair | The mapper engine and editor. The Portal fork [omarchy-gamepad-mapping](https://github.com/TechLuddite/omarchy-gamepad-mapping) keeps its MIT notice and records its own changes. |
| [Voxtype](https://github.com/peteonrails/voxtype), Peter Jackson and contributors | Local dictation. The ARM64 release is signature-verified before installation ([licenses/voxtype-MIT.txt](licenses/voxtype-MIT.txt)). |
| [llama.cpp](https://github.com/ggml-org/llama.cpp), Georgi Gerganov and contributors, and [Arm KleidiAI](https://github.com/ARM-software/kleidiai) | Native ARM64 Turnip Vulkan and KleidiAI local inference server deployed by `native/inference/` and `native/voice/`. Built from upstream source on the device under MIT and Apache-2.0; no upstream source is copied into this repository. |
| [IBM Granite 4.0](https://huggingface.co/ibm-granite/granite-4.0-350m), IBM Corp. | Base model (`ibm-granite/granite-4.0-350m`, Apache-2.0) for the LoRA fine-tuned Tier-1 voice action router [`TechLuddite/Luddite-Voice-Router-Granite-350M`](https://huggingface.co/TechLuddite/Luddite-Voice-Router-Granite-350M) deployed by `native/voice/odin-voice-router.service`. No model weights are committed to this repository. |
| [qualcomm/fastrpc](https://github.com/qualcomm/fastrpc) and [snapdragon-toolchain](https://github.com/snapdragon-toolchain/docker) contributors | Userspace FastRPC runtime (`libcdsprpc.so`) and cross-compilation toolchain used to verify `ggml-hexagon` (`libggml-htp-v73.so`) on the Portal Hexagon v73 CDSP. Built locally under BSD-3-Clause; no upstream source or device DSP binaries are committed to this repository. |
| [Steam](https://store.steampowered.com/about/), [Steam Runtime](https://github.com/ValveSoftware/steam-runtime) and [Proton](https://github.com/ValveSoftware/Proton), Valve and contributors | The native ARM64 client and runtime, and x86 games through FEX. |
| [FEX-Emu](https://github.com/FEX-Emu/FEX) and [FEX RootFS](https://github.com/FEX-Emu/RootFS) contributors | x86 translation and guest libraries for Steam. |
| [Gliff](https://github.com/omacom/gliff), Omacom and contributors | Remote desktop over SSH. `native/gliff/` holds the Portal launcher and profile. |
| [BlueZ](https://github.com/bluez/bluez) and [Blueman](https://github.com/blueman-project/blueman) contributors | The Bluetooth stack and pairing agent. |
| [omarchy-pkgs](https://github.com/omacom/omarchy-pkgs), [omarchy-emacs](https://github.com/scottjones/omarchy-emacs) (Scott Jones) and [LazyVim](https://github.com/LazyVim/LazyVim) (Folke) | Package recipes and editor setups that upstream cards C005, C006, C023 and C026 propose fixes for. |
| [linux-msm/qbootctl](https://github.com/linux-msm/qbootctl), Caleb Connolly and contributors | Marks the native boot slot successful. |
| [AOSP AVB](https://android.googlesource.com/platform/external/avb/) | avbtool, used to write empty slot verification metadata. |
| [bkerler/edl](https://github.com/bkerler/edl) | Read-only EDL capture of the pre-install UFS image. |
| Arch Linux ARM, Mesa/Freedreno/Turnip, PipeWire, WirePlumber, Hyprland, Quickshell, Qt, GTK, python-evdev, BusyBox, OpenSSH, NetworkManager and Avahi contributors | The distribution, graphics, audio, desktop, input, recovery and maintenance access foundations. |
| [Menci/docker-archlinuxarm](https://github.com/Menci/docker-archlinuxarm) and QEMU contributors | The ARM base container of the first root filesystem build, and user emulation for the current builder. |

## Research and prior art

These were inspected for design or hardware leads. No code from them is copied
unless the table above says so.

| Project and people | What it informed |
| --- | --- |
| [SteamOS-ARM-SM8550](https://github.com/MaSieS4Fun/SteamOS-ARM-SM8550) (MaSi) and [SteamOS ARM Port](https://github.com/hashtagbasit/SteamOS-ARM-Port) (Basit) | SM8550 kernel fixes, Odin audio profiles and handheld power, fan and LED controls. |
| [Panel de Control](https://github.com/Hooandee/panel-de-control), [decky-colores](https://github.com/Hooandee/decky-colores) (Hooandee) and [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) contributors | Hardware control panel designs. The Portal hardware panel is original MIT code. |
| [Armbian](https://github.com/armbian/build), [Armada](https://github.com/armada-os/armada) and [Renegade Project](https://renegade-project.tech/) | Earlier native Odin installation and boot-image work. |
| [Linaro](https://devboardsforandroid.linaro.org/en/latest/devices/sm8x50.html) and Collabora | SM8550 slot metadata and loader recovery. |
| [Better Handheld Keyboard](https://github.com/AdamLovattDevOps/better-handheld-keyboard) (Adam Lovatt) and [gamepad-osk](https://github.com/0x90shell/gamepad-osk) (0x90shell) | Controller and split keyboard designs. |
| [Luddite Gestures](https://github.com/TechLuddite/luddite-gestures) and [SeeFix](https://github.com/TechLuddite/SeeFix), TechLuddite | Reading existing mapper configuration without taking it over, and the evidence-first verification method. |

## This project

TechLuddite's work here is the installation and recovery process, the Portal
integration code, the mapper adaptation and the device verification. It does
not replace the authorship or licensing of the work above. Firmware, device
images, keys, recordings and raw captures are never committed.
