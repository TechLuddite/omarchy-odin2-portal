# Desktop touch gestures

Local stock-desktop adaptation of Simon Schubert's **moarchy.gestures**, kept in
the Portal repository as plugin `techluddite.touch-gestures`. This is a modified
derivative, not an official standalone Simon release. See `upstream.json` and
`LICENSE` for pinned sources and attribution.

- Start at the bottom edge and swipe left/right at least56 logical theme-scaled
  pixels to move to the next/previous existing workspace (wrapping).
- Swipe up from that edge at least56 pixels to summon the stock Omarchy menu.
- With the keyboard visible, swipe right from the narrow left-edge target near
  the keyboard's top to dismiss it. This is the earlier Odin Interfaces
  adapter, relocated here with its geometry and threshold unchanged.

The bottom input band is8 theme-scaled logical pixels high, transparent, on the
first output, with no reserved screen space or keyboard focus. That small band
receives input instead of the underlying app, including pointer clicks; it is
hidden while the OSK is visible to preserve access to every key. Wayland keeps
delivering a touch to its initial surface as the finger leaves the edge. Taps,
short swipes, downward swipes and canceled/stranded touches run no command.

The mobile home, navigation pill, app drawer/recents/shade, app close/Back,
empty-workspace creation, long-press agent, trace probes and shell-private
dependencies are omitted. Stock bar, menu, tiling and launcher remain in use.
Only release actions run stock commands; no input-device daemon is installed.

`KeyboardDismiss.qml` observes the retained `~/.local/bin/odin-osk-state` helper
and invokes `~/.local/bin/odin-stock-keyboard hide`. Those helpers remain owned
by the Portal integration and installed by
`native/install-portal-helpers.py`. The plugin fails closed for dismissal if its observer
exits. There must be no second KeyboardDismiss in Odin Interfaces.

Installation/update and recovery are recorded in
`docs/history/desktop-touch-gestures-20261019.md` in the repository. Do not run the old
mobile desktop installer on the active native controller test build.
