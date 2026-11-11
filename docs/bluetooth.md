# Bluetooth on the AYN Odin 2 Portal

This page covers Bluetooth pairing and input on the Portal's stock Omarchy
desktop. Current state: the stock Omarchy Bluetooth bar and panel are in use,
and Blueman's applet supplies the BlueZ pairing agent because `/usr/bin/bt-agent`
is absent on the ARM install. A Razer Basilisk X mouse and a ThinkPad Compact
Bluetooth Keyboard with TrackPoint are paired, bonded and accepted for input
(2026-10-12 to 2026-10-15). Clean first-connection keyboard behavior, sustained
use, Portal cold-boot reconnect and fresh-install pairing remain open.

## Release requirement: a pairing agent

A release install must provide a BlueZ pairing agent. On the current Portal,
the stock `bt-agent.service` is enabled but skipped because `/usr/bin/bt-agent`
is absent (checked 2026-10-20). The Blueman applet's `AuthAgent` supplies the
passcode and confirmation prompts instead. Blueman was installed by the
mobile-era `install-bluetooth.sh`, which is no longer part of this repository.

The release must therefore either install the package that provides
`/usr/bin/bt-agent` for aarch64 or install Blueman and keep its applet running.
Whichever is chosen needs a fresh-install check: pair a keyboard that asks for
a passcode, then confirm typing and reconnect after keyboard off/on. Neither
route has been tested on a fresh install as of 2026-11-06.

## Current setup

| Component | State |
|---|---|
| Controller | WCN7850, hci0 powered and not rfkill-blocked. Firmware loads. |
| BlueZ | 5.87-2. Bond requirements left enabled. |
| User interface | Stock Omarchy Bluetooth bar item and panel. |
| Pairing agent | Blueman 2.4.6-2 applet (`app-blueman@autostart.service`, ordinary XDG autostart) registers the default KeyboardDisplay agent. |
| Blueman tray icon | Removed on 2026-10-20: `!ShowConnected` and `!StatusIcon` added to `org.blueman.general plugin-list`, redundant `graphical-session.target.wants/blueman-applet.service` link disabled. The applet and `AuthAgent` stay loaded. |
| Blueman dialogs | `notification-daemon` setting false, so passcodes use Blueman's GTK dialog. ConnectionNotifier plugin disabled to stop routine connect/disconnect dialogs. |
| HID | Kernel UHID built in, HIDP loadable. The ThinkPad (17EF:6048) uses `hid-generic`. No device-specific Lenovo or Razer driver was needed. |

Do not stop the Blueman applet. It is the only pairing agent on this install.
Full removal of Blueman needs a working replacement for keyboard passkey
authentication first. To reverse the 2026-10-20 tray change, remove only the two
plugin-list entries rather than overwriting newer settings.

## Pairing a keyboard that asks for a passcode

1. Put the keyboard in pairing mode. For a ThinkPad Compact keyboard that was
   paired before, [Lenovo's guide](https://download.lenovo.com/pccbbs/options/0b40361.pdf)
   describes Fn+Delete.
2. Pair from the stock Bluetooth panel.
3. Blueman shows a six-digit passcode. Type it on the keyboard and press Enter.
4. If Blueman later shows a service authorization prompt (Always accept,
   Accept, Deny), approve it.
5. Confirm typing and pointer input. `Connected` alone does not prove input
   works, and `ServicesResolved` was observed false on a keyboard with working
   input.

For a Basilisk X, fresh pairing mode is the BT slider, then both side buttons
plus DPI for three seconds until the indicator double-blinks repeatedly. See
[Razer's instructions](https://mysupport.razer.com/app/answers/detail/a_id/5387).

A device that reports Paired without Bonded and has no stored LinkKey is an
incomplete pairing. Forget it and pair again from fresh pairing mode.

## Accepted

| Date | Result |
|---|---|
| 2026-10-12 | Basilisk X pointer input after fresh pairing. |
| 2026-10-12 | ThinkPad passcode pairing through the normal Pair flow with Blueman's agent, terminal typing (`echo bluetooth-ok`) and TrackPoint movement. |
| 2026-10-12 | One ThinkPad power cycle (off three seconds, on one second, no Fn+Delete): typing and TrackPoint reconnect without a code. |
| 2026-10-15 | Mouse reconnect fast with no extra steps. |
| 2026-10-15 | Keyboard input restored after a keyboard restart and an allow/accept prompt, after the panel had reported Connected with no input. |

## Open

- Clean initial keyboard connection and repeatable keyboard reconnect. On
  2026-10-15 the journal recorded an input authorization cancellation, an
  input-hid connect failure (busy) and a socket timeout before the keyboard
  interfaces registered. The cause is unconfirmed.
- Blueman's applet logged repeated `KeyError` exceptions in
  `BluezAgent._on_device_property_changed` (line 142) on 2026-10-15. This is a
  lead, not an established cause.
- Explicit mouse off/on timing, sustained connection, Bluetooth service restart
  and Portal cold-boot reconnect.
- Fresh-install pairing with either agent route (see the release requirement).
- New-device pairing on the stock desktop. The 2026-10-20 audit kept the agent
  loaded but did not pair a new device.

## Retired mobile integration

The mobile-era Bluetooth tooling (`install-bluetooth.sh`, the mobile panel
helpers and an unaccepted GTK4 pairing wizard) targeted the retired mobile
shell and was removed from this repository. Do not run copies of it on the
stock desktop.

## Upstream

[Candidate 001](upstream-prs/001-bluetooth-bond-state.md) separates trust,
pairing and saved bonds in Simon Schubert's mobile Bluetooth panel. It is
submitted as [SimonSchubert/omarchy-mobile PR #1](https://github.com/SimonSchubert/omarchy-mobile/pull/1),
commit `93a14a9`.

## Privacy

Raw logs, pairing material and peripheral and controller identifiers stay
outside the repository and in the device's root-only BlueZ state directory.
Do not publish `/var/lib/bluetooth` or capture ordinary user keystrokes for a
diagnostic report.

## Credits

[BlueZ](https://github.com/bluez/bluez),
[Blueman](https://github.com/blueman-project/blueman), Arch Linux ARM,
Simon Schubert's mobile panel and Omarchy's Bluetooth controls. See BlueZ's
[agent API](https://github.com/bluez/bluez/blob/5.87/doc/org.bluez.Agent.rst)
and [agent-manager API](https://github.com/bluez/bluez/blob/5.87/doc/org.bluez.AgentManager.rst)
for the authentication callbacks and default-agent behavior.
