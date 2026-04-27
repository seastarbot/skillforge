"""Tests for the skill scaffold."""

from __future__ import annotations

from pathlib import Path

import pytest

from skillforge.models import ScaffoldConfig
from skillforge.scaffold import SkillScaffold


@pytest.fixture
def scaffold() -> SkillScaffold:
    return SkillScaffold()


class TestScaffold:
    def test_create_basic(self, tmp_path: Path, scaffold: SkillScaffold) -> None:
        config = ScaffoldConfig(
            name="my-skill",
            skill_type="basic",
            author="Test Author",
            description="A test skill",
            output_dir=str(tmp_path),
        )
        result = scaffold.create(config)

        assert result.exists()
        assert (result / "SKILL.md").exists()
        assert (result / ".skillforge.json").exists()
        assert (result / "examples" / "usage.md").exists()

    def test_create_mcp(self, tmp_path: Path, scaffold: SkillScaffold) -> None:
        config = ScaffoldConfig(
            name="mcp-skill",
            skill_type="mcp",
            description="MCP integration",
            output_dir=str(tmp_path),
        )
        result = scaffold.create(config)
        content = (result / "SKILL.md").read_text()
        assert "MCP" in content

    def test_create_agent(self, tmp_path: Path, scaffold: SkillScaffold) -> None:
        config = ScaffoldConfig(
            name="agent-skill",
            skill_type="agent",
            description="Agent orchestration",
            output_dir=str(tmp_path),
        )
        result = scaffold.create(config)
        content = (result / "SKILL.md").read_text()
        assert "agent" in content.lower()

    def test_skill_md_not_empty(self, tmp_path: Path, scaffold: SkillScaffold) -> None:
        config = ScaffoldConfig(
            name="not-empty",
            skill_type="basic",
            output_dir=str(tmp_path),
        )
        result = scaffold.create(config)
        content = (result / "SKILL.md").read_text()
        assert len(content) > 100

    def test_list_templates(self, scaffold: SkillScaffold) -> None:
        templates = scaffold.list_templates()
        assert len(templates) == 4
        names = [t["name"] for t in templates]
        assert "basic" in names
        assert "mcp" in names
        assert "agent" in names
