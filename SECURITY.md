# Security

Please report security problems privately through GitHub's
[private vulnerability reporting](https://github.com/TechLuddite/omarchy-odin2-portal/security/advisories/new)
instead of a public issue.

Relevant areas include the maintenance SSH setup (`native/install-maintenance-ssh.sh`),
the narrow sudo grant for theme changes (`native/install-theme-passwordless.py`),
the update guard (`native/portal-update/`) and the RAM installer's USB-only
diagnostics (`bootstrap/`).

Problems in Omarchy, the kernel or other upstream components belong with
those projects.
