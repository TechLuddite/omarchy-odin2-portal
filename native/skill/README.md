# The this-device agent skill

`this-device/` is an agent skill for coding agents that run on the Portal
itself. It tells them where this device differs from stock Omarchy, which
rules of the stock `omarchy` skill do not apply here, and what needs the
person's go-ahead. It is installed beside the stock Omarchy skills and in the
same way: one directory, linked into each agent's skill directory.

| File | Contents |
| --- | --- |
| `this-device/SKILL.md` | Device summary, the rules that override the `omarchy` skill, the ask-first list, device services |
| `this-device/updates.md` | The update guards, what package work is allowed, the reviewed update in outline |
| `this-device/boot-kernel.md` | Boot chain, ESP files, kernel and module trees, the kernel install sequence |
| `this-device/recovery.md` | Backup locations, desktop repairs, what to do when the device does not boot |
| `this-device/scripts/portal-state` | Read-only state report, text or `--json`. Exit 1 when a check fails |
| `this-device/reference.json` | Kernel release and hashes of the reference unit, which `portal-state` compares against |
| `install.py` | Installer |

## Install

As root on the Portal, from a checkout or a copy of this directory:

```sh
./install.py install --user <desktop user>
./install.py status --user <desktop user>
```

The skill is copied to `/usr/local/share/odin2-portal/skills/this-device`,
because `/usr/share/omarchy/` belongs to the Omarchy package. It is linked
into `~/.agents/skills`, `~/.claude/skills` and every other skill directory of
the user that holds the stock `omarchy` link. Grok reads `~/.claude/skills`,
and OpenCode reads `~/.agents/skills` and `~/.claude/skills`. On the reference
unit on 2026-11-24, `grok inspect` (1.0.92) and `opencode debug skill`
(1.19.0) both listed `this-device`.
A `this-device` directory of the user's own is left in place. Omarchy's
migrations only relink their own skill names, so an update does not remove
the link. `remove` deletes the links and the directory.

`--agents-md` also adds a four-line marked block to `~/.agents/AGENTS.md`, the
file Omarchy links into every agent harness. A skill is read only when the
agent decides its description matches the task. The block is read in every
session. It is off by default because it edits a file the user owns.

## Keeping it correct

The sheets restate facts from `docs/`. When a kernel, boot image, UCM profile
or guard changes, update `reference.json` and the sheets in the same commit
as the documentation, then reinstall. `VERSION` in the installed copy names
the commit it came from.

Automated testing beyond the installer fixtures in
`native/tests/test_skill.py` is planned in backlog item R8.

Scripts in the skill only read. Anything that changes the device stays in
`native/` with its own documentation.
