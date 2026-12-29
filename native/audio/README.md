# PipeWire real-time scheduling on the Odin 2 Portal

Stock Omarchy installs `rtkit` via `install/omarchy-base.packages`, but the
Portal's Arch ARM rootfs does not ship `rtkit` or `/etc/security/limits.d/`
real-time limits. Without `RLIMIT_RTPRIO`, PipeWire's `data-loop.0` runs at
normal `SCHED_OTHER` (`nice 0`) and drops ALSA frames (`hw:AYNOdin2,0p ...
resync`) whenever a CPU burst occurs (e.g. games, builds, or Pocket-TTS).

Install paths on the Portal (user `techluddite` is already in `audio`):

- `99-odin-audio-realtime.conf` -> `/etc/security/limits.d/99-odin-audio-realtime.conf`
- `30-odin-audio-rt.conf` -> `/etc/systemd/system/user@.service.d/30-odin-audio-rt.conf`
- `10-pipewire-realtime.conf` -> `~/.config/systemd/user/pipewire.service.d/10-realtime.conf`

After reload/restart of `pipewire.service`, `ps -T -o pid,tid,psr,cls,rtprio,ni,comm -p $(pgrep -x pipewire)`
reports `pipewire` at `nice -11` and `data-loop.0` at `SCHED_FIFO` priority `88`,
with zero `mod.rt: RTKit error` entries in `journalctl --user -u pipewire`.
