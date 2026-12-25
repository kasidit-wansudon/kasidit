#!/usr/bin/env python3
"""The version and the counts in the four manifests match the files that ship."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins/kasidit"
MANIFESTS = [
    ROOT / ".claude-plugin/marketplace.json",
    ROOT / ".thclaws-plugin/marketplace.json",
    PLUGIN / ".claude-plugin/plugin.json",
    PLUGIN / ".thclaws-plugin/plugin.json",
]


class Manifest(unittest.TestCase):
    def test_versions_match_the_changelog(self):
        latest = re.search(r"^## \[([\d.]+)\]", (ROOT / "CHANGELOG.md").read_text(), re.M).group(1)
        for path in MANIFESTS:
            versions = set(re.findall(r'"version": "([\d.]+)"', path.read_text()))
            self.assertEqual(versions, {latest}, path)

    def test_counts_match_the_files(self):
        commands = len(list((PLUGIN / "commands").glob("*.md")))
        agents = sum("Deprecated stub" not in p.read_text() for p in (PLUGIN / "agents").glob("*.md"))
        texts = MANIFESTS + [ROOT / "README.md", ROOT / "docs/thclaws-setup.md", PLUGIN / "install-thclaws.sh"]
        for path in texts:
            text = path.read_text()
            for n in re.findall(r"(\d+)\*{0,2} (?:slash )?commands", text):
                self.assertEqual(int(n), commands, path)
            for n in re.findall(r"(\d+)\*{0,2} (?:specialist )?agents", text):
                self.assertEqual(int(n), agents, path)

    def test_every_command_is_in_the_wiki(self):
        wiki = (ROOT / "docs/wiki/Commands.md").read_text()
        for path in (PLUGIN / "commands").glob("*.md"):
            self.assertIn(f"### `/{path.stem}`", wiki)


if __name__ == "__main__":
    unittest.main()
