-- Portal update guard. Omarchy's default/hypr/envs.lua puts $OMARCHY_PATH/bin
-- first in PATH, ahead of the wrappers in /usr/local/bin that block
-- `omarchy update`, `omarchy-update` and `omarchy-migrate`. Put a directory
-- that holds only those three wrappers in front for everything Hyprland
-- starts. The order of every other entry stays as Omarchy set it.
local guard = "/usr/local/lib/odin-portal-update/guard-bin"
local omarchy_bin = (os.getenv("OMARCHY_PATH") or "/usr/share/omarchy") .. "/bin"
local path = { guard, omarchy_bin }
for entry in (os.getenv("PATH") or "/usr/local/bin:/usr/bin"):gmatch("[^:]+") do
  if entry ~= guard and entry ~= omarchy_bin then table.insert(path, entry) end
end
hl.env("PATH", table.concat(path, ":"))
-- Portal update guard: keep the update wrappers ahead of the stock commands.
