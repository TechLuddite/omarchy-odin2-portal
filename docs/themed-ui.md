# Omarchy-native Portal interfaces

Every custom desktop interface in this project follows Omarchy's themed shell
UI, including buttons added inside the Controller Control editor. The Controls,
Voice, Microphone Check and controller mode toast panels render through the
user-owned `techluddite.odin-ui` shell plugin in [native/ui/](../native/ui/).
The mapper's Back, search, results and editor buttons use `qs.Ui` controls and
popup palette roles. [The interface standard](ui-standard.md) applies to all
future changes. The [direct dictation display](direct-dictation.md) follows the
same standard.

The status overlay that odin-ui carried until 2026-11-10 is replaced by Bugs
(`TechLuddite/Bugs`, see [repositories.md](repositories.md)). odin-ui is
installed without it.

## Backend and deployment

Controls and voice processing remain Python-owned. `ui_bridge.py` exchanges
bounded JSON over owner-only Unix sockets in the 0700 runtime UI directory.
Sockets are 0600 with peer-UID checks. No shell commands or raw input or audio
cross the bridge. QML sends a heartbeat every 250 ms while open. Commands
require a heartbeat younger than two seconds. Backend shutdown follows
connection loss, 2.5 seconds without a heartbeat, or six seconds without
initial readiness. Voice and Microphone Check retain their capture and process
cancellation paths. Transcription and status text are transient.

`native/install-odin-controls.py` installs and enables the UI plugin and backs
up its assets and shell config. The dictation installer also supplies the
shared bridge under `/usr/local/lib/odin-ui/`. Install the controls and UI
bundle before launching its Microphone Check frontend. UI plugin assets live
in a dated directory under `~/.config/omarchy/plugins/`. The plugin declares
`keepLoaded`, so changed QML needs a fresh plugin directory or an Omarchy shell
restart when rescanning does not reload it.

Controls installer backups are written under
`~/.local/state/odin-harness-controls/backups/`. To revert, stop owned
diagnostic processes, restore the backed-up UI and backend files and shell
config together, then restart the shell and previous services. Preserve
current bindings, the stock keyboard and the latest selected theme rather than
restoring an old snapshot.

## Checks and limits

Checks from the 2026-10-14 migration: the native ARM suite passed 84 tests,
including socket permissions, heartbeat loss, malformed and oversized messages,
refused unknown actions and capture refusal without frontend readiness. The
mapper's 59 host tests passed, and all changed QML parsed with the installed Qt
tool. Controls, Voice and Microphone Check launch through the live shell with
no recording on open. Live Catppuccin Latte and Tokyo Night checks passed:
theme foreground, background and accent update while panels are open, the
mode toast renders and panel heights stay within the work area. Controls uses
500×533 logical pixels in the landscape layout, Voice 600×278 and Microphone
Check 600×284. QML layers follow their content.

The keyboard picker renders shared Back, search and results controls. Back
returns to the editor without changing the live bindings. Physical comfort,
accessibility, sustained rotation and voice use remain separate acceptance work.

## Credits

Omarchy (David Heinemeier Hansson and contributors) supplies the shared UI kit.
Quickshell and Qt supply the rendering, IPC and socket primitives. This plugin
and its bridge are original integration code. Existing mapper and Omarchy
notices remain in place.
