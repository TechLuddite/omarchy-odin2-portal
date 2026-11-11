# Primary app installation and acceptance, 2026-10-13

The later level-2 batches update the current inventory to
66/0/2/24/0. This page keeps the original primary tier's package and fixture
results. Its 25-entry snapshot is not the latest count.

All **20 apps from the original level-1 tier** are installed on the native
ARM64 Portal. The inventory now has 25 installed/present standard
entries and no remaining level-1 installation gaps. Higher-effort apps are
tracked separately. This page distinguishes installed packages, demonstrated
workflows and remaining acceptance.

Credit Omarchy's app integration and templates to David Heinemeier Hansson and
contributors, Simon Schubert's mobile desktop work, Arch Linux ARM's signed
packages, and each application's authors. [CREDITS](../CREDITS.md) and
[sources.json](../sources.json) record the components and provenance. No
application binaries, private profiles, QR codes or captured media are published.

## Installation and desktop repairs

The existing signed ARM catalogs supplied 22 app packages plus `cups`,
`cups-filters`, `cups-pk-helper` and `playerctl`. The first transaction installed
151 packages including dependencies, downloading 637.88 MiB and adding
2669.87 MiB. Printing/media companions followed. There was no full system
upgrade or boot change. The running kernel requires pacman's per-command
`--disable-sandbox-filesystem`. Signature verification stays enabled. Exact
package versions, signature-validation readback and cached archive hashes are
in the source ledger. `python-evdev` was installed separately for disposable
synthetic pointer tests.

Use [native/install-primary-apps.sh](../native/install-primary-apps.sh) with
its [Lua asset](../native/primary-apps-window-rules.lua). Its root phase installs
the package set and enables local CUPS socket activation. Its desktop-user
phase integrates the existing read-only Omarchy templates:

- Adds missing image/TUI/terminal launchers and makes the existing mpv drawer
  entry visible, preserving its other fields.
- Preserves the package editor entries' translations, MIME types and `%F`
  file arguments while routing Helix/Vim through the chosen terminal. Helix
  uses its correct `Helix.desktop` ID. The earlier generated duplicate is removed.
- Seeds an absent terminal preference with Foot. Without that explicit
  preference, adding Alacritty changes the terminal resolver's fallback.
  Existing explicit preferences, terminal configs and the Firefox browser
  default remain intact.
- Connects Helix to the existing rendered Omarchy theme.
- Corrects Chromium native messaging manifests to executable `/usr/bin/`
  helpers. The mobile layout has no `/usr/share/omarchy/bin/` equivalents.
- Centers narrowly matched LibreOffice/Kdenlive file dialogs and Kdenlive's
  Rendering dialog at 1100×580 logical pixels. Before the fix, LibreOffice Save
  requested 1231×1042 at a negative Y coordinate. Kdenlive Rendering also
  exceeded the usable height. Newly mapped dialogs now fit, with the filename,
  Save and Render controls visible. Main editor windows retain their layout.

The current display is 1280×720 logical pixels at scale 1.5. Revisit these
device-specific rule dimensions after a scale/orientation change. Integration
backups are written under `~/.local/state/odin-primary-apps/backups/`.
Both installer phases passed a repeat run: all 26 requested packages were
already current, user integration added no duplicate imports/backups, and
Hyprland reload/configerrors passed. CUPS listens on loopback port 631.
[Deployment instructions](../native/primary-apps.md) give the two-phase commands.

## Demonstrated app workflows

The screen was inspected through native Wayland screenshots throughout the
tests. Original fixtures are reproducible with
[scripts/make-app-fixtures.py](../scripts/make-app-fixtures.py), requiring
Pillow, fontconfig and FFmpeg. They include selectable two-page PDF text,
a text/image fixture, a one-page Xournal annotation and four seconds of
H.264 video with silent AAC audio. Device fixtures, logs and host evidence are
kept outside the repository.

| App | Observed workflow |
|---|---|
| Chromium | HTTPS page and local image/video render. WebGL reports ANGLE/FD740/OpenGL ES 3.2. On-screen keyboard opens and a synthetic click on its A key enters `a` in the address bar. |
| Disk Usage | `dua aggregate` and `dua i` scan the fixture folder. Interactive row navigation changes selection. The installed drawer entry starts in the user's home. |
| Lazygit | Disposable repository displays untracked content/diffs. Staging one hunk changes the real Git index, confirmed by `git diff --cached`. |
| LibreOffice | Writer edits the fixture, saves ODT and reopens its added text. ZIP metadata/content independently confirm ODF format and the edit. Fresh Save dialog fits after the rule. |
| Evince | Two-page PDF renders. Zoom changes from 88.8% to 106.6%. Selecting the second thumbnail renders page 2. PDF text is selectable. |
| Image Viewer | imv displays the fixture. `imv-msg` zoom enlarges it visibly. |
| Media Player | mpv plays the Kdenlive export with `gpu-next`. `playerctl` verifies Playing → Paused → Playing. `--hwdec=auto` explicitly falls back to software decoding. |
| Nautilus preview | Sushi's current `org.gnome.NautilusPreviewer2.ShowFile` interface renders the image preview. |
| GNOME Disks | Read-only display shows the UFS device and partitions. No storage-editing controls were exercised. |
| Print Settings | UI connects to the local CUPS scheduler and shows no configured printers. |
| Kdenlive | Imports the four-second clip, switches to 720p/30, inserts it into the timeline, saves and reopens the project. GUI MP4-H264/AAC export finishes in about four seconds. Ffprobe verifies 1280×720 H.264/AAC and 4.010667-second duration. Fresh Rendering dialog fits. |
| Xournal++ | GUI adds text, saves and reopens the annotation. Compressed document content confirms it. PDF export and extracted PDF text retain the edit. Launch/export used `--disable-audio`. |
| Tmux | Isolated server creates a session. Visible Foot client attaches and runs the known fixture command. The test server is removed afterward. |
| yt-dlp | Generic local HTTP extractor downloads the synthetic clip. `cmp` confirms exact bytes. |
| Tesseract OCR | English recognition returns all three known fixture lines exactly. |
| Signal | Native app reaches a readable unlinked QR screen. |
| Helix | Interactive edit/save/quit and reopen display the saved text with the Omarchy theme. |
| Vim | Interactive edit/save/quit and reopen display the saved text. Separate batch edit also passes. |
| Alacritty | Native themed window executes a shell command and writes its expected marker file. |
| Kitty | Native themed window executes a shell command and writes its expected marker file. |

Chromium's actual Copy URL shortcut (`Alt+Shift+L`) reaches the repaired native
host and copies the fixture URL. Download Video (`Alt+Shift+D`) downloads the
local MP4 to Videos, with exact byte comparison. The original clipboard is
restored, and the uniquely named synthetic download is removed after testing.
The tests used a disposable profile, with copies of the manifests in that
profile's NativeMessagingHosts directory.

Chromium's normal `gnome-libsecret` configuration asks to create a Default
Keyring on first use. The prompt was cancelled. No password/keyring was created.
Browsing/extension tests used `--password-store=basic` only in the disposable
test profile, with no account credentials saved. The installed normal browser
keeps its secure-store configuration. Password saving/unlocking remains pending.
Firefox remains the browser default, so the mobile web-app fallback still
selects Epiphany. Direct Chromium app windows and a user choice of browser are separate work.
The subsequent level-2 batch adds an explicit Chromium route
for the restored shipped launchers, while preserving that generic mobile helper
and the Firefox default.

## Verification limits and cleanup

Input in this session was synthetic keyboard/pointer input, including the
on-screen-keyboard click. It does not establish hands-on touchscreen/stylus
acceptance, user typing or sustained use for every app. Signal linking and
messaging, real printer discovery/output, audible media output, hardware video
decode, YouTube/public-site extraction, DRM and deeper editor/office/video
workflows remain explicit follow-ups. No microphone recording took place.

Early automation tried several shortcuts before the target widget was ready.
Menu/buttons and final screenshots/readback resolved those tests. Ending the
first Writer test unit through systemd caused a recovery prompt for its own
saved fixture. That test recovery state was cleared, and later Writer/project
reopen checks used saved files and normal window closure. It was not an
unattended application-crash acceptance result.

The last Omarchy TUI helper test initially used a bare systemd service: its
`setsid` fork was cleaned up as the service exited, leaving no window. Keeping
the test service alive with `ExitType=cgroup`, as UWSM already does for its own
service launches, verifies the existing helper opens Helix in the selected Foot
terminal. This was a test-lifecycle correction, not a packaged-helper change.
Both final editor desktop entries then opened a fixture whose name contains
spaces through `gio launch`, with the file contents visible in Foot. Comparison
with the signed package entries shows only `Exec` and `Terminal` changed.

Test windows, transient test services, local HTTP/debug endpoints and the SSH
debug tunnel were closed. Fixtures and evidence are kept outside the
repository. Existing Omakade and Theme Settings windows were preserved. System
services report no failed units. The user manager retains an earlier Blueman
failure from before this app work: its early-start GTK icon lookup had no display, while a
separate desktop Blueman applet/tray is running. This is recorded separately
from app-installation health and does not extend Bluetooth acceptance.

The ESP V3 KERNEL still hashes to
`3c6b2569a964ec8c04b5bc96950df3921d58b016b77d40fd72fa597c10986763`.
Wi-Fi maintenance remained available. USB initially had a configured gadget
but no host IPv4 route. Assigning the documented host address restored root
SSH through USB with the same pinned host identity. [Access notes](access.md)
describe that backup connection. Cold boot, headset, dictation, OBS gameplay
capture and the theme-password backlog were not retested here.

Verification references: [Arch Linux ARM Chromium](https://archlinuxarm.org/packages/aarch64/chromium),
[Kdenlive rendering](https://docs.kdenlive.org/en/exporting/render.html),
[MPV manual](https://mpv.io/manual/stable/) and
[Hyprland dispatchers](https://wiki.hypr.land/configuring/core/dispatchers/).
Their documentation guides the test method. Device observations above are
the acceptance evidence.
