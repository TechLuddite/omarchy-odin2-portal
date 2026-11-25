#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Install the this-device agent skill on an AYN Odin 2 Portal.

Run as root on the Portal, from a checkout or a copy of this directory:

    install.py install --user <desktop user> [--version <commit>] [--agents-md]
    install.py status  --user <desktop user>
    install.py remove  --user <desktop user>

install copies this-device/ to /usr/local/share/odin2-portal/skills/this-device
and links it into every agent skill directory of the user that already holds
the stock `omarchy` skill link, plus ~/.agents/skills and ~/.claude/skills.
A directory of the user's own named this-device is left in place.

--agents-md also adds a marked block to ~/.agents/AGENTS.md, the file Omarchy
links into every agent harness. Without the flag that file is not touched.
"""
import argparse
import os
import pwd
import shutil
import subprocess
import sys
from pathlib import Path

NAME = "this-device"
SOURCE = Path(__file__).resolve().parent / NAME
SHARE = Path("/usr/local/share/odin2-portal/skills")
SKILL_DIRS = (".agents/skills", ".claude/skills", ".codex/skills", ".pi/agent/skills",
              ".gemini/config/skills", ".hermes/skills")
ALWAYS = (".agents/skills", ".claude/skills")
BEGIN = "<!-- this-device skill: begin -->"
END = "<!-- this-device skill: end -->"
BLOCK = f"""{BEGIN}
This machine is an AYN Odin 2 Portal running the Omarchy port. Read the
`this-device` skill before the `omarchy` skill and before any system change.
Never run `omarchy update`, `pacman -Syu` or `pacman -Sy` here. Ask the person
before any reboot, package update or write to `/boot`.
{END}
"""


def skill_dirs(home):
    found = []
    for relative in SKILL_DIRS:
        directory = home / relative
        if relative in ALWAYS or (directory / "omarchy").is_symlink():
            found.append(directory)
    profiles = home / ".hermes/profiles"
    if profiles.is_dir():
        for profile in sorted(profiles.iterdir()):
            if (profile / "skills" / "omarchy").is_symlink():
                found.append(profile / "skills")
    return found


def as_user(user, function, *arguments):
    """Run a file operation with the user's ids, so links and directories are theirs."""
    if os.geteuid() != 0:
        return function(*arguments)
    sys.stdout.flush()
    child = os.fork()
    if child == 0:
        try:
            os.setgroups([])
            os.setgid(user.pw_gid)
            os.setuid(user.pw_uid)
            function(*arguments)
        except Exception as error:  # reported by the parent through the exit code
            print(f"  {error}", file=sys.stderr)
            os._exit(1)
        sys.stdout.flush()
        os._exit(0)
    return os.waitpid(child, 0)[1] == 0


def link(directory, target):
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / NAME
    if destination.exists() and not destination.is_symlink():
        print(f"  left in place (not a link): {destination}")
        return
    temporary = directory / f".{NAME}.new"
    if temporary.is_symlink():
        temporary.unlink()
    temporary.symlink_to(target)
    temporary.replace(destination)
    print(f"  linked {destination}")


def unlink(directory, target):
    destination = directory / NAME
    if destination.is_symlink() and Path(os.readlink(destination)) == target:
        destination.unlink()
        print(f"  removed {destination}")


def version(explicit):
    if explicit:
        return explicit
    done = subprocess.run(["git", "-C", str(SOURCE), "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else "unknown"


def agents_md(home, add):
    file = home / ".agents/AGENTS.md"
    text = file.read_text() if file.is_file() else ""
    if BEGIN in text and END in text:
        text = text[:text.index(BEGIN)] + text[text.index(END) + len(END):].lstrip("\n")
        text = text.rstrip("\n") + "\n" if text.strip() else ""
    if add:
        text = text.rstrip("\n") + ("\n\n" if text.strip() else "") + BLOCK
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_name(file.name + ".this-device.new")
    temporary.write_text(text)
    temporary.replace(file)
    print(f"  {'wrote' if add else 'cleared'} the block in {file}")


def install(arguments, user, home):
    if not (SOURCE / "SKILL.md").is_file():
        sys.exit(f"{SOURCE}/SKILL.md not found")
    model = Path("/proc/device-tree/model")
    name = model.read_text(errors="replace").strip("\x00\n ") if model.is_file() else ""
    if "Odin 2 Portal" not in name and not arguments.force:
        sys.exit(f"This is not an AYN Odin 2 Portal (model: {name or 'unreadable'}). Use --force to install anyway.")
    target = SHARE / NAME
    staged = SHARE / f".{NAME}.new"
    previous = SHARE / f".{NAME}.old"
    SHARE.mkdir(parents=True, exist_ok=True)
    for leftover in (staged, previous):
        if leftover.exists():
            shutil.rmtree(leftover)
    shutil.copytree(SOURCE, staged, ignore=shutil.ignore_patterns("__pycache__"))
    (staged / "VERSION").write_text(f"omarchy-odin2-portal {version(arguments.version)}\n")
    for entry in [staged, *staged.rglob("*")]:
        os.chmod(entry, 0o755 if entry.is_dir() or entry.parent.name == "scripts" else 0o644)
    if target.exists():
        target.rename(previous)
    staged.rename(target)
    if previous.exists():
        shutil.rmtree(previous)
    print(f"installed {target} ({(target / 'VERSION').read_text().strip()})")
    for directory in skill_dirs(home):
        as_user(user, link, directory, target)
    if arguments.agents_md:
        as_user(user, agents_md, home, True)


def remove(user, home):
    target = SHARE / NAME
    for directory in skill_dirs(home):
        as_user(user, unlink, directory, target)
    file = home / ".agents/AGENTS.md"
    if file.is_file() and BEGIN in file.read_text():
        as_user(user, agents_md, home, False)
    if target.exists():
        shutil.rmtree(target)
        print(f"removed {target}")


def status(home):
    target = SHARE / NAME
    stamp = target / "VERSION"
    print(f"{target}: {stamp.read_text().strip() if stamp.is_file() else 'not installed'}")
    good = target.is_dir()
    for directory in skill_dirs(home):
        destination = directory / NAME
        if destination.is_symlink() and Path(os.readlink(destination)) == target:
            state = "linked"
        elif destination.exists():
            state = "the user's own, not this skill"
        else:
            state, good = "missing", False
        print(f"  {destination}: {state}")
    block = (home / ".agents/AGENTS.md")
    print(f"  AGENTS.md block: {'present' if block.is_file() and BEGIN in block.read_text() else 'absent'}")
    return 0 if good else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("install", "status", "remove"))
    parser.add_argument("--user", required=True)
    parser.add_argument("--version", help="commit to record in VERSION (default: git HEAD of this checkout)")
    parser.add_argument("--agents-md", action="store_true")
    parser.add_argument("--force", action="store_true", help="install on a machine that is not a Portal")
    arguments = parser.parse_args()
    user = pwd.getpwnam(arguments.user)
    home = Path(user.pw_dir)
    if arguments.action == "status":
        return status(home)
    if os.geteuid() != 0:
        sys.exit("Run as root: the skill is installed under /usr/local/share.")
    if arguments.action == "install":
        install(arguments, user, home)
        return status(home)
    remove(user, home)
    return 0


if __name__ == "__main__":
    sys.exit(main())
