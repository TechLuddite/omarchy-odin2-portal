# Primary app installation

`install-primary-apps.sh` installs exactly the 20 level-1 app entries in the
October 13 inventory, with their package companions. It rejects other device
models/architectures. Read the live transaction before using it on a later
system: it uses existing sync databases and does not refresh or upgrade the
custom Portal BSP.

Run the two phases over the documented maintenance connections after staging
the script and `primary-apps-window-rules.lua` together on the device:

```bash
ssh odin2-root 'bash /tmp/install-primary-apps.sh --packages'
ssh odin2 'bash /tmp/install-primary-apps.sh --user'
```

The package phase includes CUPS, its filters/PolicyKit helper, and playerctl.
It enables local CUPS socket activation for Print Settings. The pacman filesystem
sandbox exception is scoped to this invocation, matching the running kernel's
known limitation.

The desktop-user phase fills missing image/media and TUI launchers, optional
terminal defaults and Helix's existing rendered-theme integration. Disk Usage
opens the user's home rather than the whole root filesystem. It fixes the
mobile base's hidden mpv launcher and Chromium native messaging manifests that
otherwise point to nonexistent `/usr/share/omarchy/bin/` hosts. Replaced files
are backed up privately under `~/.local/state/odin-primary-apps/backups/`.
Existing terminal/editor/browser defaults and application configurations are
preserved. If no terminal preference file exists, the installer explicitly seeds
Foot as the preference: installing Alacritty otherwise changes lexical fallback
selection. Its packaged Omarchy desktop entry supplies the terminal argument
keys required for TUI window identities. Chromium app windows must be tested directly while Firefox remains
the default; the existing fallback web-app helper uses Epiphany with that
default. No GUI launches occur during installation.

Helix/Vim entries retain the installed package's comments, translations, icons,
MIME types and other metadata. Only their main `Exec`/`Terminal` keys change to
the Omarchy terminal wrapper with `%F` file arguments. Earlier exact generated
stubs are backed up/repaired; other user customizations are preserved. Helix uses
the package's uppercase `Helix.desktop` ID, retiring only this installer's exact
old lowercase duplicate.

The user phase also loads `hypr.primary-apps` after the mobile policy, with
backups of replaced user-owned files. Its narrowly matched LibreOffice/Kdenlive
file dialogs and Kdenlive's exact `Rendering — Kdenlive` dialog float centered
at 1100×580 logical pixels for the Portal's current
1280×720 logical display. Validate `hyprctl reload` and `hyprctl configerrors`
using the live user-manager environment, then close/reopen the dialog: the
[official rules](https://wiki.hypr.land/Configuring/Basics/Window-Rules/)
apply size/float/center on initial mapping. Changing display scale/orientation
requires revisiting these device-specific dimensions. Physical touch/OSK
acceptance remains separate from screenshot/geometry checks.

Integration credits: Omarchy by David Heinemeier Hansson and contributors,
source pin `0534987009061cbe2dacdde4ad564092ab698d12`, MIT. Omarchy launcher,
terminal and native-messaging templates are copied/rendered locally at runtime;
their hashes are checked before integration. Editor desktop entries instead
retain metadata from the signed installed Helix/Vim packages. All packaged
sources remain read-only. This installer adds original TUI wrappers using Omarchy's existing
launch helper. Re-inspect/re-pin the templates after an Omarchy update.

Package success is separate from acceptance. Verify native package versions,
app windows and one actual workflow per app; review the screen for readability.
Use disposable documents, repository, images and a silent generated video.
Check edit/save/reopen, PDF/image viewing, clipboard/native-host behavior, media
controls, and Kdenlive import/edit/export. Validate Print Settings against the
local scheduler without modifying disks or configuring an unknown printer.
Signal account linking, physical printer output, physical touch/OSK behavior,
audible media output and hardware video decode need their own evidence. Keep
logs/screenshots/fixtures private, and record results in the main inventory.

For an automated GUI test launched as a transient service, use the live user
manager environment and `--property=ExitType=cgroup`:

```bash
systemd-run --user --collect --property=ExitType=cgroup \
  --unit=odin-tui-check omarchy-launch-tui --app-id=odin-launcher-check \
  helix /path/to/disposable-fixture.txt
```

The packaged helper uses `setsid`, which forks when the service command is
already a process-group leader. A transient service with the default main-PID
lifetime can exit and stop that child before it opens a terminal. The cgroup
lifetime matches UWSM's service-mode behavior; the ordinary Omarchy drawer
instead launches through a UWSM scope. A failed bare-service test does not by
itself establish a launcher failure. This test setting leaves launchers and
packaged helpers unchanged.
