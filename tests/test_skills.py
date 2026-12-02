import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
LEGACY = {
    "checkpoint": "Save current project state and recent decisions to .planning/.",
    "review": "Critical code review of the current branch's changes.",
    "ship": "PR prep and submission. Runs lint, tests, and build.",
    "worktree": "Spin up a new git worktree for parallel development.",
}


def skill_names(root: Path) -> set[str]:
    return {entry.parent.name for entry in root.glob("*/SKILL.md")}


def install(home: Path, provider: str, *options: str) -> str:
    result = subprocess.run(
        [str(ROOT / "install.sh"), provider, *options],
        env={**os.environ, "HOME": str(home)},
        capture_output=True, text=True, check=True,
    )
    return result.stdout


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


class SkillCatalogTests(unittest.TestCase):
    def test_providers_publish_the_same_names_and_references(self) -> None:
        names = skill_names(ROOT / "claude/skills")
        self.assertEqual(names, skill_names(ROOT / "codex/skills"))
        self.assertTrue({"josh-test", "planning-checkpoint", "ship-issue"} <= names)
        self.assertTrue(names.isdisjoint(LEGACY))
        for provider in ("claude", "codex"):
            skills = ROOT / provider / "skills"
            catalog = (skills / "README.md").read_text()
            self.assertEqual(set(re.findall(r"\[Full spec\]\(([^/]+)/SKILL.md\)", catalog)), names)
            for name in names:
                entry = (skills / name / "SKILL.md").read_text()
                self.assertEqual(re.search(r"^name: (.+)$", entry, re.M)[1], name)
                if provider == "claude":
                    # An unquoted bracketed hint is interpreted as a YAML sequence.
                    self.assertNotRegex(entry, r"(?m)^argument-hint:\s*\[")
                if provider == "codex":
                    ui = (skills / name / "agents/openai.yaml").read_text()
                    self.assertIn(f"${name}", ui)

    def test_install_migrates_managed_skills_and_preserves_neighbors(self) -> None:
        for provider in ("claude", "codex"):
            with self.subTest(provider=provider), tempfile.TemporaryDirectory() as tmp:
                home = Path(tmp)
                target = home / f".{provider}"
                skills = target / "skills"
                config = target / ("settings.json" if provider == "claude" else "config.toml")
                write(config, "my settings")
                for name, description in LEGACY.items():
                    write(skills / name / "SKILL.md", f"---\nname: {name}\ndescription: >\n  {description}\n---\n")
                for entry in ("synced/account/pdf/SKILL.md", ".system/example/SKILL.md", "mine/SKILL.md"):
                    write(skills / entry, "keep")
                write(target / "workflows/mine.js", "keep")
                write(skills / "josh-test/SKILL.md", "old alias")

                preview = install(home, provider, "--skills-only", "--dry-run")
                self.assertIn(str(skills / "ship"), preview)
                self.assertFalse((home / ".assistant-config-backups").exists())
                self.assertEqual((skills / "josh-test/SKILL.md").read_text(), "old alias")
                install(home, provider, "--skills-only")
                self.assertEqual(config.read_text(), "my settings")
                backup, = (home / ".assistant-config-backups").iterdir()
                for name in LEGACY:
                    self.assertFalse((skills / name).exists())
                    self.assertTrue((backup / "skills" / name / "SKILL.md").is_file())
                self.assertEqual((backup / "skills/josh-test/SKILL.md").read_text(), "old alias")

                write(skills / "review/SKILL.md", "independent local review")
                install(home, provider)
                self.assertEqual((skills / "review/SKILL.md").read_text(), "independent local review")
                self.assertEqual(config.read_bytes(), (ROOT / provider / config.name).read_bytes())
                for entry in ("synced/account/pdf/SKILL.md", ".system/example/SKILL.md", "mine/SKILL.md"):
                    self.assertEqual((skills / entry).read_text(), "keep")
                self.assertEqual((target / "workflows/mine.js").read_text(), "keep")
                if provider == "claude":
                    self.assertTrue((target / "workflows/analyze-issue.js").is_file())
                for path in (ROOT / provider / "skills").rglob("*"):
                    if path.is_file() and path.parent != ROOT / provider / "skills":
                        installed = skills / path.relative_to(ROOT / provider / "skills")
                        self.assertEqual(installed.read_bytes(), path.read_bytes())
