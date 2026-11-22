# Portal boot splash

Status: not working, and removed from the maintainer's Portal on 2026-11-22.
Do not install it as it stands. See the last record below.

Meant to show the current Omarchy background while the Portal boots, in place
of the systemd status lines. It writes no boot image, initramfs or kernel
command line.

## How it works

- The kernel command line is fixed inside `/boot/KERNEL` and has no `splash`,
  so stock `plymouth-start.service` shows nothing. `plymouth-start.conf`
  starts `plymouthd` with `--kernel-command-line` set to the real command line
  plus `quiet splash plymouth.splash=odin-portal`. The theme is named there
  because `omarchy-settings` rewrites `/etc/plymouth/plymouthd.conf` on every
  upgrade.
- `odin-portal.script` draws `background.png` scaled to cover the screen.
  The file is a link to `/var/lib/odin-boot-splash/background.png`.
- `odin-boot-splash-sync` (user script) renders the image behind
  `~/.local/state/omarchy/current/background` to that PNG.
  `odin-boot-splash.path` runs it when the theme or background changes.
- `plymouth-quit.conf` runs `plymouth deactivate` in place of `quit`.
  `plymouthd` drops DRM master and its tty, and its last frame stays scanned
  out while tty1 logs in and starts Hyprland.
- `plymouth-quit-wait.conf` makes that unit return at once. `getty@tty1` is
  ordered after it, and `plymouthd` now outlives the getty start.
- `getty-tty1.conf` turns off `TTYReset` and `TTYVTDisallocate` for tty1. Both
  return the VT to text mode, which puts the console over the frame.
- `odin-boot-splash-quit.service` runs `plymouth quit --retain-splash` 2 s
  after a Wayland socket appears under `/run/user/`. With no socket after
  30 s it runs `plymouth quit`, which returns tty1 to text mode.
- `system-quiet.conf` sets `ShowStatus=error`, so systemd prints only failed
  units before the splash starts.

## Limits

- The first second still shows kernel text and the kernel logo. Removing
  them needs `quiet` in the boot image command line, which is a boot write.
- Plymouth shows a still image. The motion intro plays in the desktop session.
- `/var/lib/odin-boot-splash` is owned by the desktop user, and `plymouthd`
  reads the PNG in it as root at boot.
- If Hyprland fails to start, the image stays for up to 30 s before the
  console returns.

## Install and remove

```sh
scp -r native/boot-splash odin2-root:/root/
ssh odin2-root 'cd /root/boot-splash && ./install-boot-splash.sh USER'
ssh odin2 'systemctl --user daemon-reload && systemctl --user enable --now odin-boot-splash.path && systemctl --user start odin-boot-splash.service'
```

Remove: run `systemctl disable odin-boot-splash-quit.service`, delete the five
`10-odin-boot-splash.conf` drop-ins under `plymouth-start.service.d/`,
`plymouth-quit.service.d/`, `plymouth-quit-wait.service.d/` and
`getty@tty1.service.d/` in `/etc/systemd/system/` and under
`/etc/systemd/system.conf.d/`, run `systemctl daemon-reload`, and disable
`odin-boot-splash.path`.

## Record, 2026-11-22

Agent-written, not human reviewed. From the Plymouth debug log of the first
boot: the override theme loaded, the 1080x1920 panel was presented as a
1920x1080 display, the animation started 2.18 s after kernel start and
`quit --retain-splash` ran at 3.98 s. No physical observation of the screen is
recorded.

## Record, 2026-11-22, second revision

Agent-written, not human reviewed. The operator reported that the image showed
only briefly between console text. The journal of that boot shows Plymouth
started at 1.92 s and `quit --retain-splash` ran at 2.85 s. The getty on tty1
started at 2.89 s and Hyprland at 5.9 s, so the console showed for about 3 s
after the splash. The handoff was changed to `deactivate` with the deferred
quit described above.

## Record, 2026-11-22, removal

Agent-written, not human reviewed. The operator rebooted with the second
revision and reported no improvement and a slow boot. The journal of that boot
shows the getty on tty1 started at 2.85 s, the login session opened at 9.2 s
and `graphical.target` was reached after 32.9 s. The cause was not traced. The
30 s limit in `odin-boot-splash-quit` is the likely source of the last figure.
At the operator's request the system units, drop-ins and quit script were
moved to `boot-splash-removed/` in the update bank and
`odin-boot-splash.path` was disabled. The Plymouth theme directory,
`/var/lib/odin-boot-splash` and the user script and units remain on the
device and are inert.
