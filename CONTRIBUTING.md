# Contributing

This port targets one device, the AYN Odin 2 Portal. Reports and changes from
other Portal owners are welcome.

## Reporting a problem

Open an issue with:

- The Portal model and storage size.
- The kernel (`uname -r`) and Omarchy version.
- What you did, what you expected and what happened, in the fewest steps you
  can.

Do not attach device images, partition dumps, logs that contain account data,
or screenshots with personal content. A factory reset does not make an image
safe to share.

## Changing code

1. Keep a change to one concern, and describe how you tested it.
2. Say which results come from the device and which from fixtures or mocks.
   Hardware acceptance is recorded in [docs/hardware.md](docs/hardware.md).
3. Do not run input-injection, uinput, ALSA or PipeWire tests on a desktop
   that is in use. See [AGENTS.md](AGENTS.md) for the testing limits.
4. Run `python3 scripts/audit-public-tree.py` before committing. Install it as
   the pre-commit hook.
5. Credit adapted work in [CREDITS.md](CREDITS.md), pin its revision in
   [sources.json](sources.json), keep its notice, and list non-MIT files in
   [LICENSE](LICENSE).

Fixes that belong upstream go to the owning project. The
[contribution catalog](docs/upstream-prs/README.md) tracks them.
