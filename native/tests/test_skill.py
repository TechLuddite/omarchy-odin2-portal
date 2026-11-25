# SPDX-License-Identifier: MIT
"""Fixtures for the this-device skill: its front matter, links and installer paths."""
import importlib.util
import os
import re
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skill"
spec = importlib.util.spec_from_file_location("skill_install", SKILL / "install.py")
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)


class SkillFiles(unittest.TestCase):
    def test_front_matter(self):
        text = (SKILL / "this-device/SKILL.md").read_text()
        match = re.match(r"---\nname: (\S+)\ndescription: >\n((?:  .+\n)+)---\n", text)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), "this-device")
        self.assertLess(len(" ".join(match.group(2).split())), 1024)

    def test_relative_links_resolve(self):
        for sheet in (SKILL / "this-device").glob("*.md"):
            for target in re.findall(r"\]\(([^)#]+)\)", sheet.read_text()):
                if "://" not in target:
                    self.assertTrue((sheet.parent / target).exists(), f"{sheet.name}: {target}")

    def test_state_script_is_executable(self):
        self.assertTrue(os.access(SKILL / "this-device/scripts/portal-state", os.X_OK))


class Links(unittest.TestCase):
    def test_links_follow_the_stock_skill_and_keep_user_directories(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            target = home / "share/this-device"
            target.mkdir(parents=True)
            (home / ".codex/skills").mkdir(parents=True)
            (home / ".codex/skills/omarchy").symlink_to(target)
            (home / ".pi/agent/skills").mkdir(parents=True)
            (home / ".claude/skills/this-device").mkdir(parents=True)
            directories = install.skill_dirs(home)
            self.assertEqual({str(entry.relative_to(home)) for entry in directories},
                             {".agents/skills", ".claude/skills", ".codex/skills"})
            for directory in directories:
                install.link(directory, target)
                install.link(directory, target)
            self.assertEqual(os.readlink(home / ".codex/skills/this-device"), str(target))
            self.assertFalse((home / ".claude/skills/this-device").is_symlink())
            install.unlink(home / ".codex/skills", target)
            self.assertFalse((home / ".codex/skills/this-device").exists())

    def test_agents_md_block_is_added_once_and_removed(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            (home / ".agents").mkdir()
            file = home / ".agents/AGENTS.md"
            file.write_text("My own rule.\n")
            install.agents_md(home, True)
            install.agents_md(home, True)
            self.assertEqual(file.read_text().count(install.BEGIN), 1)
            self.assertTrue(file.read_text().startswith("My own rule.\n"))
            install.agents_md(home, False)
            self.assertEqual(file.read_text(), "My own rule.\n")


if __name__ == "__main__":
    unittest.main()
