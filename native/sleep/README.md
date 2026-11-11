# Sleep and resume helpers (mainline kernel)

Installed by hand for s2idle on mainline Linux 7.4-rc1.
See [the 7.4 test record](../../docs/mainline-kernel.md).

| File | Installed at | Purpose |
|---|---|---|
| `odin-resume-stamp` | `/usr/lib/systemd/system-sleep/` | Writes the boot-clock resume time to `/run/odin-resume-stamp` |
| `odin-power-menu` | `~/.local/bin/` | Power key action: ignores a press within 2 s of resume, else `omarchy-menu toggle system` |
| `62-odin2-tsens-no-wake.rules` | `/etc/udev/rules.d/` | Turns off wakeup for the qcom tsens thermal sensors, which otherwise end s2idle within seconds while the chip cools after load |
| `odin-wifi-resume` | `/usr/lib/systemd/system-sleep/` | After resume, rescans every second and connects the most recently used Wi-Fi network as soon as it is visible |

The power key binding is one line in `~/.config/hypr/bindings.lua`:

    o.rebind("XF86PowerOff", "Power menu", os.getenv("HOME") .. "/.local/bin/odin-power-menu", { locked = true })

Also changed on the Portal: `suspend.target` unmasked (hibernate and hybrid
sleep stay masked), and the user unit `omarchy-sleep-lock.service` masked
because the Portal has no lock screen and must not need a keyboard after
resume.

Rollback: delete the two hooks and the wrapper, remove the `o.rebind` line
(backup in `~/.local/state/odin-power-key/`), `systemctl --user unmask
omarchy-sleep-lock.service`, and `systemctl mask suspend.target`.
