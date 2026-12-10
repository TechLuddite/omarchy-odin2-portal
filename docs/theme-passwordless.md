# Passwordless theme changes, 2026-10-14

The Portal now permits its browser theme-color helper without a password.
Two complete desktop-session theme commands passed without authentication:
Tokyo Night (5.34 seconds), then the original Everforest (2.94 seconds).
The original wallpaper link was preserved. A theme change from Settings then
completed without a password prompt, confirmed on the device. This accepts the
theme-prompt repair. The separate OSK accessibility failure at other
authentication dialogs remains open.

## Cause

`omarchy-theme-set` calls `omarchy-theme-set-browser`, which invokes
`/usr/bin/omarchy-theme-set-browser-policy` on every theme change. It updates
only `BrowserThemeColor` and `BrowserColorScheme` at four fixed browser policy
locations. The helper validates one six-digit lowercase hexadecimal argument.
With no terminal and no matching passwordless sudo grant, it invokes `pkexec`.

The former Docker rootfs builder copied Omarchy's commands and profile but omitted
its dedicated theme sudoers file. The installed sudo configuration contained
only ordinary password-required wheel access. A temporary unprivileged
`pkexec` stand-in confirmed the exact authorization request without opening a
dialog or entering a password. This identifies a reproducible theme prompt.
The earlier root-prompt/OSK observation did not establish its initiating action.

Omarchy already provides this narrow permission in
[`etc/sudoers.d/omarchy-theme-browser`](https://github.com/basecamp/omarchy/blob/0534987009061cbe2dacdde4ad564092ab698d12/etc/sudoers.d/omarchy-theme-browser).
Credit David Heinemeier Hansson and Omarchy contributors. The inspected mobile
builder also copies that file. This is a local rootfs integration omission,
not evidence for a new upstream helper defect or PR.

## Repair and deployment

[`native/install-theme-passwordless.py`](../native/install-theme-passwordless.py)
installs `/etc/sudoers.d/zz-odin-theme-browser` for the user named by `--user` only, with
run-as root, a six-digit lowercase hexadecimal argument regex and a SHA256
digest pin for the reviewed root-owned helper. The filename sorts after
`wheel`, since sudo uses the last matching grant. The helper hash is
`644aefa2176223e606c36552dd4c047be6ca8ded6635de90f298a3a086b89180`, matching
both the installed file and upstream source at Omarchy
`0534987009061cbe2dacdde4ad564092ab698d12`. Source and rule hashes are in
[`sources.json`](../sources.json).

The installer checks trusted path ownership, refuses an unreviewed helper,
validates sudoers before and after an atomic rule install, checks effective
permissions without executing privileged commands, and restores the previous
rule if validation fails. It records the old rule or its absence under
`/var/backups/odin2-portal/`. The former builder invoked it after creating the
desktop user and wheel rule, before initial theme application. The current
image already ships Omarchy's own rule (see [rootfs-builder.md](rootfs-builder.md)).
Existing builder and recovery scripts were not rerun on the installed Portal.

Deployed with root maintenance:

```bash
scp native/install-theme-passwordless.py odin2-root:/root/
ssh odin2-root 'python3 /root/install-theme-passwordless.py --user USER'
```

The installer writes a rollback record under `/var/backups/odin2-portal/`.
On the test device the rule was absent before this repair. To roll back this first installation:

```bash
ssh odin2-root 'rm /etc/sudoers.d/zz-odin-theme-browser && visudo -c'
```

Future helper updates invalidate the pinned grant. Review the changed helper
before deliberately updating its digest in the installer and reinstalling.
Do not remove the argument restriction or enable blanket passwordless sudo.

## Verification and boundaries

- Python compilation, builder/configuration Bash syntax, complete native
  `visudo -c`, and a repeated install pass.
- Three valid colors succeed through the real helper without a terminal.
  Eight effective-policy checks deny passwordless access for malformed colors,
  extra arguments, `id` and a shell. Actual `sudo -k -n /usr/bin/id` still fails
  because a password is required. Existing main sudoers and wheel files have
  byte-identical before/after hashes.
- Both full theme commands ran through the real desktop user manager, with
  background changes suppressed and original selection read back afterward.
  Logs are empty. No polkit/pkexec journal entries appeared during the checks.
  User-manager Hyprland configerrors is empty. Stock keyboard's scope and the
  dashboard remain running. Capture remains masked.
- None of the helper's four managed-policy directories currently exists on
  the Portal. Therefore its privileged write is a no-op here. No new browser
  policy root or secure-store/account configuration was added. The missing
  grant nevertheless caused authentication before that directory check.
  Actual browser accent-policy refresh is not accepted by these tests.

Test evidence is kept outside the repository. No passwords, input events,
screenshots or audio were captured. The graphical theme test on the device is
accepted separately from the automated checks. Preserve any theme selected
afterward rather than restoring the earlier test selection.

## 2026-12-09: Omarchy 4.6 splash theme rule and `wheel` ordering

After updating to `omarchy-dev 4.6.0.r8981.ge828d50-1`, theme switches invoked
`omarchy-theme-set-splash` -> `/usr/bin/omarchy-theme-set-splash-colors`, which
prompted via `pkexec` and reported `Theme retint failed: omarchy-theme-set-splash`
when dismissed.

### Cause

`omarchy-dev` ships `/etc/sudoers.d/omarchy-theme-splash` (plus `omarchy-bluetooth`,
`omarchy-dns`, `omarchy-locale-generate`, `omarchy-theme-browser`, and
`omarchy-tzupdate`) with narrow `%wheel ALL=(root) NOPASSWD:` rules. On the
Portal, the initial install placed `%wheel ALL=(ALL:ALL) ALL` in
`/etc/sudoers.d/wheel`. Because sudoers evaluates drop-ins in lexicographic
order and applies the last matching rule, `wheel` sorted after every `omarchy-*`
file and overrode all of their `NOPASSWD` grants.

### Fix and verification

- Backed up `/etc/sudoers.d/wheel` to `/root/.local/state/sudoers-order-fix/20261209T090700Z/wheel`
  and moved it atomically to `/etc/sudoers.d/00-wheel` (`0440 root:root`),
  validated with `visudo -c`.
- Confirmed `sudo -n -l -l /usr/bin/omarchy-theme-set-splash-colors ...` matches
  `/etc/sudoers.d/omarchy-theme-splash` with `Options: !authenticate`.
- Confirmed `OMARCHY_PATH=/usr/share/omarchy /usr/bin/omarchy-theme-set-splash </dev/null`
  exited `0` without prompting and updated `/var/lib/omarchy/login/colors` and
  `/var/lib/omarchy/login/shutdown.png`.
- Confirmed ordinary `sudo -n true` still requires a password.
