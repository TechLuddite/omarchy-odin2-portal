-- Portal file dialogs can request a desktop-sized surface above/below the
-- 1280x720 logical display. Keep their filename and action rows reachable.
-- Uses Omarchy's o.window helper; packaged defaults remain read-only.
-- Syntax checked against the official Hyprland Window Rules documentation:
-- https://wiki.hypr.land/Configuring/Basics/Window-Rules/ (October 13, 2026).
-- These are map-time rules: reopen an existing dialog after loading them.

o.window({ class = "^soffice$", title = "^(Open|Save|Save As)$" }, {
  name = "portal-libreoffice-file-dialog",
  float = true,
  center = true,
  size = { 1100, 580 },
})

-- Native Qt uses org.kde.kdenlive; its XWayland desktop entry also advertises
-- kdenlive. The Rendering dialog also exceeds the usable desktop height.
-- Match only file/render dialogs, leaving the project/editor window alone.
o.window({
  class = "^(org\\.kde\\.kdenlive|kdenlive)$",
  title = "^((Open|Save|Save As|Open File|Save File|Open Project|Save Project)( — Kdenlive| - Kdenlive)?|Rendering — Kdenlive)$",
}, {
  name = "portal-kdenlive-file-dialog",
  float = true,
  center = true,
  size = { 1100, 580 },
})
