# Portal interface standard

All enabled project desktop panels use Omarchy's actual shell UI components.
Use `import qs.Ui as Ui` and `import qs.Commons as Theme`, with `Ui.Button`,
`Ui.TextField`, `Ui.Toggle`, `Ui.CursorSurface` and `Ui.BorderSurface` as
appropriate. Read the installed shell's `README.md`, `plugins/README.md` and
`plugins/dev-gallery/GalleryPanel.qml` before extending a panel.

Use `Theme.Color.popups` for popup foreground/background/border roles and
`Theme.Color.accent` for selection. Bind dimensions, typography, spacing,
corner radius and border states to `Theme.Style` and `Theme.Border`. Preserve
live bindings so theme changes apply while a panel is open. Use the shared
controls' hover, pressed, focus and selected states. Qt Controls may supply
behavior such as Popup and ScrollBar, with Omarchy surfaces for their paint.
Do not substitute generic Qt/GTK buttons or a separately maintained imitation
of Omarchy CSS. Keep packaged `/usr/share/omarchy/` files read-only.

New desktop frontends belong in user-owned plugins. Python processes can own
hardware, capture, transcription and application logic, with a bounded private
state/action bridge to QML. Actions must be explicit and whitelisted. A capture
backend must refuse recording without its visible frontend and stop when that
frontend disappears. Opening diagnostics must not itself record or play audio.
Panels grow to their content and scroll only when their available work area
requires it. Preserve the selected stock keyboard and live user bindings.

A status display has one intentional color exception: green, blue, amber and
red status meanings stay fixed. The active theme owns its surface, text,
typography and controls. A subtle status tint, ring or rail and a badge carry
the semantic color, with a glyph and text as additional cues.

Original GTK workshop apps are coding fixtures, not project desktop integration
panels. [themed-ui.md](themed-ui.md) describes the current panels and their
checks.
