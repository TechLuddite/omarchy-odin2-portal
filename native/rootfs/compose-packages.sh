#!/bin/bash
# Print the Portal image's package set: Omarchy's aarch64 defaults from the
# runtime being installed, with Arch Linux ARM names, plus portal.packages.
#
# Usage: compose-packages.sh OMARCHY_PATH
#   OMARCHY_PATH  The runtime's /usr/share/omarchy (an image root's copy or
#                 one extracted from the verified omarchy-dev archive).
#
# The rename and exclusion rules follow omacom/omarchy-iso
# builder/aarch64-package-filter.sh. Anything unknown is passed through, so
# pacman fails the build when a name does not resolve.
set -euo pipefail

omarchy_path=${1:?Usage: compose-packages.sh OMARCHY_PATH}
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
defaults=$omarchy_path/../../bin/omarchy-pkg-defaults
[[ -x $defaults || -f $defaults ]] || defaults=$(command -v omarchy-pkg-defaults)

{
  printf '%s\n' base omarchy-dev omarchy-settings-dev
  OMARCHY_PATH=$omarchy_path bash "$defaults" aarch64 | while read -r package; do
    case $package in
      # Arch Linux ARM still ships Neovim under its previous name.
      nvim) echo neovim ;;
      vi) echo ex-vi-compat ;;
      # Kernels and their headers come from ROCKNIX for the Portal, staged
      # separately with the boot images.
      linux | linux-omarchy | linux-t2 | linux-headers | linux-omarchy-headers | linux-t2-headers) ;;
      *) echo "$package" ;;
    esac
  done
  sed -e 's/[[:space:]]*#.*$//' -e '/^[[:space:]]*$/d' "$here/portal.packages"
} | awk '!seen[$0]++'
