# Maintenance access

This page describes how a desktop host reaches the Portal for maintenance. The
installed setup gives key-only SSH to the desktop user and to root over Wi-Fi,
with the Portal advertised by an mDNS `.local` name. A USB Ethernet (ECM) link
is the fallback when Wi-Fi is unavailable. SSH password and keyboard-interactive
login stay disabled, root's password stays locked, and the desktop user keeps
ordinary password-protected `wheel` sudo. Last verified on a Portal on
2026-10-12 (Wi-Fi) and 2026-10-13 (USB fallback).

## How it works

| Piece | Source file | Effect on the Portal |
| --- | --- | --- |
| Root key-only rule | [native/maintenance-ssh.conf](../native/maintenance-ssh.conf) | Installed as `/etc/ssh/sshd_config.d/20-maintenance.conf`. For root it requires public-key authentication, reads keys only from `/root/.ssh/authorized_keys_maintenance` and sets `AuthorizedKeysCommand none`. |
| Installer | [native/install-maintenance-ssh.sh](../native/install-maintenance-ssh.sh) | Installs the rule and the client public key, configures Avahi, enables `sshd` and `avahi-daemon`. |
| Client template | [native/maintenance-ssh-client.conf](../native/maintenance-ssh-client.conf) | Host-side `~/.ssh/config` entries for a desktop-user alias and a root alias. |
| USB gadget | [native/usb-gadget.sh](../native/usb-gadget.sh) | Installed by the rootfs builder as `/usr/local/sbin/omarchy-usb-gadget`. Creates an ECM gadget and assigns `192.168.77.2/30` to `usb0` on the Portal. |
| Earlier USB-only rule | [native/usb-maintenance-ssh.conf](../native/usb-maintenance-ssh.conf) | Bring-up rule that allowed root key login only from `192.168.77.1` to `192.168.77.2`. The installer deletes it from the device. The file is kept as a record. |

### Install on the Portal

Copy the `native/` files to the Portal and run, as root on the ARM64 Portal:

```bash
native/install-maintenance-ssh.sh CLIENT_PUBLIC_KEY
```

`CLIENT_PUBLIC_KEY` is the path to a file holding exactly one `ssh-ed25519`
public key from the maintenance host. The script refuses to run unless it is
root on `aarch64` and the device tree model is `AYN Odin 2 Portal`. It then:

1. Saves the existing `/etc/ssh/sshd_config.d`, `/etc/avahi/avahi-daemon.conf`,
   `/etc/ufw` (when present) and any previous maintenance key under
   `/var/backups/odin2-portal/ssh-maintenance-TIMESTAMP/`.
2. Installs the key as `/root/.ssh/authorized_keys_maintenance` (mode 0600),
   the root rule as `20-maintenance.conf` and the all-account key-only rule
   [native/maintenance-ssh-key-only.conf](../native/maintenance-ssh-key-only.conf)
   as `10-native.conf`, and removes `20-usb-maintenance.conf`.
3. Runs `sshd -t`. On failure it restores the saved drop-ins and exits.
4. Sets `host-name=odin2portal` and `allow-interfaces=wlp1s0` in Avahi's
   `[server]` section, so the `.local` name never resolves to the USB link.
5. Where ufw is installed, allows TCP port 22 in on `wlp1s0` and `usb0` only.
6. Enables and starts `sshd` and `avahi-daemon`, reloads `sshd` and restarts Avahi.

The host name `odin2portal` and the Wi-Fi interface `wlp1s0` are written into
the script. A release installer needs them as parameters. The script runs after
installation. The base rootfs builder still installs its initial SSH policy.

mDNS works only on a local network that passes multicast DNS. This setup creates
no Internet tunnel and no router port forward. The Wi-Fi profile must have
NetworkManager autoconnect enabled for access after a reboot.

### Set up the host

Merge [native/maintenance-ssh-client.conf](../native/maintenance-ssh-client.conf)
into `~/.ssh/config`. The template expects:

- the private client key at `~/.ssh/odin2-portal`, mode 0600,
- `REPLACE_WITH_PORTAL_USER` replaced with the desktop user's name,
- the Portal's host keys pinned in `~/.ssh/odin2-known_hosts`.

The aliases use `StrictHostKeyChecking yes`, `BatchMode yes`,
`IdentitiesOnly yes`, `AddressFamily inet` and keepalive probes. Obtain the
Portal's host key over an already trusted path, such as the USB link, before the first Wi-Fi connection. Private keys and known-hosts
files never go into Git.

### USB fallback

The Portal side of the ECM link is `192.168.77.2/30`. The host side needs
`192.168.77.1/30` on its gadget interface. If the host interface has no IPv4
address, the host routes `192.168.77.2` to its ordinary network and SSH times
out. Interface names on the host can change after a cable reconnect, so check
the host address and route each time. To reach root over USB with the same
pinned host identity as the Wi-Fi alias:

```bash
ssh -o HostName=192.168.77.2 -o HostKeyAlias=odin2portal.local odin2-root
```

### Verify

Each of these passed on the device on the dates given above:

- `sshd -t` passes, and `sshd -T -C` reports root as public-key only with
  password and keyboard-interactive authentication disabled.
- Both aliases log in without a password prompt. Root returns UID 0, the desktop
  user returns UID 1000.
- Route inspection on the Portal shows the session on `wlp1s0`, and the `.local`
  name resolves to the Wi-Fi IPv4 address.
- Root SFTP upload, download and removal pass with byte-for-byte readback.
- Both aliases still connect while the USB gadget is unbound in software.

Not yet checked: physical cable removal, and persistence of the setup across a
further reboot after installation.

## Desktop account password

The desktop user has an ordinary password used for `sudo` and the lock screen.
It never belongs in Git, chat or public notes. Credentials are kept outside
the repository and are described only by location.

To change it, open a visible terminal in the desktop user's Wayland session and
run, as root over the maintenance connection:

```bash
passwd <user>
```

The operator types the new password twice with the on-screen keyboard. Do not
capture that window, ask for the password in chat or save it on the host.
SSH stays key-only, so the desktop password never enables SSH password login.

## Reference setup

| Item | Value |
| --- | --- |
| Desktop user | `<user>` (UID 1000) |
| mDNS name | `odin2portal.local`, advertised on `wlp1s0` only |
| Desktop alias | `ssh odin2` |
| Root alias | `ssh odin2-root` (full root, no sudo or password prompt) |
| Host private key | `~/.ssh/odin2-portal` (location only) |
| Pinned host keys | `~/.ssh/odin2-known_hosts` |
| USB addresses | Portal `192.168.77.2`, host `192.168.77.1`, `/30` |
| Install backups | `/var/backups/odin2-portal/ssh-maintenance-TIMESTAMP/` on the Portal |

```bash
ssh odin2       # desktop user: <user>
ssh odin2-root  # root: full maintenance, no sudo/password prompt
```

After a cable reconnect the host's gadget interface can lose its IPv4 address.
Adding `192.168.77.1/30` to it restores the direct route for that connection
only.

## Overlay network, 2026-11-22

The maintainer's Portal also runs `zerotier-one 1.16.2-2` from the `extra`
repository as a native service, joined to the maintainer's private network.
SSH over it uses the same key-only rules as above. The network identifier and
addresses are kept out of this repository. Tailscale is still installed and
was not changed.
