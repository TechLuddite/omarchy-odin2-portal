# Direct dictation controls and display

This page covers how dictation is started, stopped and shown on the Portal.
Current state (installed 2026-10-20): the published **Luddite Voice OSD 0.1.1**
Omarchy plugin is the sole recording/processing display, the `odin-dictation`
helper routes every trigger through it, and a right-rear-paddle release
toggles dictation in OS mode. Recording, transcription and text output stay
with the local Voxtype 1.1.0 daemon described in [dictation.md](dictation.md).
The direct-toggle flow was accepted on the device on 2026-10-15. Physical
paddle dictation, sustained use, cold boot and headset behavior remain open.

## Triggers

| Trigger | Action |
|---|---|
| Super+Ctrl+X | `odin-dictation toggle` |
| F9 press / release | `odin-dictation start` / `odin-dictation stop` (push-to-talk) |
| Right rear paddle release, OS mode | Toggle dictation. Any left-paddle participation in the gesture suppresses it, including releasing left before right. Left-hold plus right-tap still changes controller mode. |
| Game mode | Desktop dictation actions are suppressed. |

The keyboard bindings live in the user-owned `~/.config/hypr/odin-dictation.lua`.
The earlier controller `MODE` → Super+Ctrl+X mapping was removed on 2026-10-20
with Controller Control's supported `unbind MODE`, leaving 13 bindings in the
Portal profile.

Usage: focus a text field, trigger once to record, trigger again to transcribe
and insert the text. A toggle during processing does not start another
recording. The display never takes keyboard focus.

## Components

| Component | Role |
|---|---|
| Voxtype 1.1.0 ARM64 CPU daemon | Capture, local Whisper base.en transcription, `wtype` output, existing 60-second recording cap and media-pause setting. |
| Luddite Voice OSD 0.1.1 | Published Omarchy plugin, source `TechLuddite/luddite-voice-osd` at `c662faf64b9ca7cf597dcf65a1b46a5453c6b08d`. Shows recording level, processing state and Cancel. Queues actions serially. |
| [native/odin-dictation](../native/odin-dictation) | Calls `omarchy-shell luddite-voice-osd status`, then sends the action through the plugin. If the plugin is unavailable, new capture is refused while stop and cancel still reach `voxtype record` directly. Never puts transcript content in a notification or log. |
| Voxtype `[osd] enabled = false` | Set manually on 2026-10-20 while idle, so Voxtype no longer launches the old `voxtype-osd` supervisor frontend. |

Live readback on 2026-10-20 reported `connected:true`, `osd_setup:ready`,
phase idle, popup hidden and no pending action or error.

## Installing

[native/install-direct-dictation.py](../native/install-direct-dictation.py)
runs as the desktop user in its session. Updated on 2026-12-26: it installs
`odin-dictation` and `~/.config/hypr/odin-dictation.lua`, removes the retired
`voxtype-osd` / `dictation.py` / `Dictation.qml` files, and enables Voxtype's
built-in Quickshell OSD (`osd.enabled = true`, `osd.frontend = "quickshell"`,
and `osd.style = "luddite"` when `voxtype info styles` advertises it, shipped in
Voxtype `v1.4.1`).

[native/odin-dictation](../native/odin-dictation) routes through `Luddite Voice
OSD` while that plugin is loaded on `voxtype-bin 1.3.2`, and falls through to
`voxtype record` gated on `[osd] enabled = true` once migrated to Voxtype
`v1.4.1+`'s built-in Quickshell `luddite` OSD. When upgrading the Portal from
`voxtype-bin 1.3.2` to `1.4.1+`, add `Environment="VOXTYPE_RUNTIME=legacy"` to
`~/.config/systemd/user/voxtype.service.d/hexagon.conf` before restarting
`voxtype.service` so the resident Hexagon `HTP0` `voxtype-gguf-worker` stays
active (~40x RT) instead of switching to in-process `voxasr` CPU.

## Accepted

| Date | Result |
|---|---|
| 2026-10-15 | Direct-toggle flow confirmed on the device. Readback saw three nonempty transcriptions, each completing in about five seconds. |
| 2026-10-20 | Voice OSD 71 host and 71 ARM checks, dictation helper 13 host/native checks, headless QML with a fake Voxtype, and live idle readback above. No live recording was made for the migration. |

## Open

- Physical right-paddle dictation and the left-paddle exclusion on the device.
- Sustained use, cold boot, post-reboot behavior and headset microphone.
- Speaker playback interaction during recording.

## Rollback

Voice OSD rollback: wait for idle dictation, disable Voice OSD, restore the original UI directory
and helper files from the matching banks under `~/.local/state/odin-bridge-voice/`,
rescan and re-enable Odin Interfaces, restore only the owned `osd.enabled`
change, and restart Voxtype while idle. Verify the old frontend connects before
recording. Paddle and binding rollback is separate, from its own backup under
`~/.local/state/odin-paddle-dictation/`. Use supported
binding edits if the profile has newer changes.

Direct-dictation rollback: stop Voxtype while idle, restore the files listed in
the backup's `paths.json` (remove files recorded as previously absent), reload
Hyprland and restart the shell and Voxtype. Do not restore a historical mapper
binding snapshot.

## Credits

Peter Jackson's Voxtype supplies the daemon, model integration, state and level
protocol, supervisor and output drivers. Its
[MIT notice](../licenses/voxtype-MIT.txt) is retained. Inspected source is
`6d2fc6ddbf791ac00d6a54dc002664010c16b100`. Omarchy, Qt and Quickshell provide
the native UI. eSpeak NG, PipeWire, wtype, GTK/PyGObject and GLib provided the
test fixture and runtime foundations. Pins and hashes are in
[sources.json](../sources.json).
