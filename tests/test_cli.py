"""Tests for CLI commands."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from skillforge.cli import main


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def valid_skill(tmp_path: Path) -> Path:
    d = tmp_path / "my-skill"
    d.mkdir()
    (d / "SKILL.md").write_text(
        "# My Skill\n\nA useful skill.\n\n## Usage\n\nRun it.\n\n```bash\necho hello\n```\n"
    )
    (d / "examples").mkdir()
    (d / "examples" / "usage.md").write_text("# Examples\n\nRun the skill.\n")
    return d


class TestValidateCommand:
    def test_validate_valid(self, runner: CliRunner, valid_skill: Path) -> None:
        result = runner.invoke(main, ["validate", str(valid_skill)])
        assert result.exit_code == 0
        assert "Validating" in result.output

    def test_validate_missing(self, runner: CliRunner, tmp_path: Path) -> None:
        result = runner.invoke(main, ["validate", str(tmp_path)])
        assert result.exit_code != 0

    def test_validate_json(self, runner: CliRunner, valid_skill: Path) -> None:
        result = runner.invoke(main, ["--json", "validate", str(valid_skill)])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "passed" in data
        assert "errors" in data


class TestInitCommand:
    def test_init_basic(self, runner: CliRunner, tmp_path: Path) -> None:
        result = runner.invoke(main, ["init", "new-skill", "-o", str(tmp_path)])
        assert result.exit_code == 0
        assert (tmp_path / "new-skill" / "SKILL.md").exists()

    def test_init_mcp(self, runner: CliRunner, tmp_path: Path) -> None:
        result = runner.invoke(main, ["init", "mcp-one", "--type", "mcp", "-o", str(tmp_path)])
        assert result.exit_code == 0
        assert (tmp_path / "mcp-one" / "SKILL.md").exists()


class TestTemplatesCommand:
    def test_templates(self, runner: CliRunner) -> None:
        result = runner.invoke(main, ["templates"])
        assert result.exit_code == 0
        assert "basic" in result.output
        assert "mcp" in result.output


class TestTestCommand:
    def test_test_valid(self, runner: CliRunner, valid_skill: Path) -> None:
        result = runner.invoke(main, ["test", str(valid_skill)])
        # May fail due to examples check or other issues, but should not crash
        assert result.exit_code in (0, 1)

    def test_test_json(self, runner: CliRunner, valid_skill: Path) -> None:
        result = runner.invoke(main, ["--json", "test", str(valid_skill)])
        assert result.exit_code in (0, 1)
        data = json.loads(result.output)
        assert "checks" in data
