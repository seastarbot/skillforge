"""Tests for the skill validator."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from skillforge.validator import SkillValidator


@pytest.fixture
def tmp_skill(tmp_path: Path) -> Path:
    """Create a minimal valid skill."""
    d = tmp_path / "test-skill"
    d.mkdir()
    (d / "SKILL.md").write_text("# Test Skill\n\nA test skill.\n\n## Usage\n\nRun it.\n")
    return d


@pytest.fixture
def validator() -> SkillValidator:
    return SkillValidator()


class TestStructureRules:
    def test_valid_skill_passes(self, tmp_skill: Path, validator: SkillValidator) -> None:
        result = validator.validate(tmp_skill)
        errors = [i for i in result.issues if i.severity == "error"]
        assert len(errors) == 0

    def test_missing_skill_md(self, tmp_path: Path, validator: SkillValidator) -> None:
        result = validator.validate(tmp_path)
        rule_ids = [i.rule_id for i in result.issues]
        assert "S001" in rule_ids

    def test_empty_skill_md(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "empty"
        d.mkdir()
        (d / "SKILL.md").write_text("")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "S002" in rule_ids

    def test_no_headings(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "nohead"
        d.mkdir()
        (d / "SKILL.md").write_text("Just some text without headings.\nMore text.\nEven more.\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "S003" in rule_ids

    def test_unclosed_code_block(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "unclosed"
        d.mkdir()
        (d / "SKILL.md").write_text("# Skill\n\n```python\nprint('hi')\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "S007" in rule_ids

    def test_non_utf8(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "badenc"
        d.mkdir()
        (d / "SKILL.md").write_bytes(b"# Skill\n\n\xff\xfe some binary\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "S006" in rule_ids


class TestContentRules:
    def test_no_code_blocks(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "nocode"
        d.mkdir()
        (d / "SKILL.md").write_text("# Skill\n\nDescription here.\nNo code blocks.\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "C002" in rule_ids

    def test_placeholder_detected(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "ph"
        d.mkdir()
        (d / "SKILL.md").write_text("# Skill\n\nReplace this placeholder text.\nMore content.\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "C005" in rule_ids

    def test_api_key_detected(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "secret"
        d.mkdir()
        (d / "SKILL.md").write_text("# Skill\n\nUse key sk-abc123def456ghi789jkl012mno.\nMore.\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "C006" in rule_ids


class TestSecurityRules:
    def test_eval_detected(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "eval"
        d.mkdir()
        (d / "SKILL.md").write_text("# Skill\n\n```python\neval(user_input)\n```\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "X001" in rule_ids

    def test_rm_rf_root_detected(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "danger"
        d.mkdir()
        (d / "SKILL.md").write_text("# Skill\n\nRun: rm -rf /\n\nMore.\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "X003" in rule_ids


class TestBestPracticeRules:
    def test_trailing_whitespace(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "ws"
        d.mkdir()
        (d / "SKILL.md").write_text("# Skill\n\nLine with trailing spaces   \nMore.\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "B005" in rule_ids

    def test_no_newline_at_eof(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "eof"
        d.mkdir()
        (d / "SKILL.md").write_bytes(b"# Skill\n\nContent.")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "B006" in rule_ids

    def test_duplicate_headings(self, tmp_path: Path, validator: SkillValidator) -> None:
        d = tmp_path / "dup"
        d.mkdir()
        (d / "SKILL.md").write_text("# Skill\n\n## Section\n\nContent.\n\n## Section\n\nMore.\n")
        result = validator.validate(d)
        rule_ids = [i.rule_id for i in result.issues]
        assert "B007" in rule_ids


class TestValidatorMeta:
    def test_list_rules(self, validator: SkillValidator) -> None:
        rules = validator.list_rules()
        assert len(rules) >= 30  # We have 55 rules
        assert all("id" in r for r in rules)

    def test_strict_mode(self, tmp_skill: Path) -> None:
        validator = SkillValidator(strict=True)
        result = validator.validate(tmp_skill)
        # Should still pass with no warnings
        assert result.ok
