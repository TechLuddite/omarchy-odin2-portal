# One-time install scripts

These scripts were applied once, during the original install on one Portal.
They are destructive and are kept for reference. They are not routine setup.

| Script | What it does | Required flag |
| --- | --- | --- |
| `partition-internal.sh` | Replaces the Android `userdata` GPT entry with a 512 MiB FAT32 ESP and an ext4 root. Deletes all `userdata` content. | `--yes-destroy-userdata` |
| `retire-android.py` | Writes the native boot images to the boot slots and turns Android `super` into a recovery filesystem. | `--yes-retire-android` |

Each script checks the expected partition geometry or pinned image hashes and
refuses to run when they do not match. The pinned hashes are the maintainer's
own builds. Read [docs/bring-up.md](../../docs/bring-up.md),
[docs/backup.md](../../docs/backup.md) and
[docs/boot-recovery.md](../../docs/boot-recovery.md) first, and capture a
verified image of your own device before running either.
