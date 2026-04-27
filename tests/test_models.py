"""Tests for data models."""

from __future__ import annotations

import pytest

from skillforge.models import SkillMetadata, ValidationIssue, ValidationResult, ScaffoldConfig


class TestSkillMetadata:
    def test_defaults(self) -> None:
        m = SkillMetadata(name="test", description="A test")
        assert m.version == "0.1.0"
        assert m.tags == []
        assert m.tools_used == []

    def test_custom(self) -> None:
        m = SkillMetadata(
            name="custom",
            description="Custom skill",
            version="2.0.0",
            author="Test",
            tags=["ai", "tool"],
            tools_used=["exec", "read"],
        )
        assert m.version == "2.0.0"
        assert len(m.tags) == 2


class TestValidationIssue:
    def test_minimal(self) -> None:
        issue = ValidationIssue(
            rule_id="S001",
            category="structure",
            severity="error",
            message="SKILL.md not found",
        )
        assert issue.file == ""
        assert issue.line is None
        assert issue.auto_fixable is False

    def test_full(self) -> None:
        issue = ValidationIssue(
            rule_id="B005",
            category="best-practice",
            severity="info",
            message="Trailing whitespace",
            file="SKILL.md",
            line=5,
            fix_suggestion="Remove whitespace",
            auto_fixable=True,
        )
        assert issue.line == 5
        assert issue.auto_fixable is True


class TestValidationResult:
    def test_ok_when_no_errors(self) -> None:
        result = ValidationResult(passed=50, errors=0, warnings=2, infos=1)
        assert result.ok is True

    def test_not_ok_with_errors(self) -> None:
        result = ValidationResult(passed=48, errors=2, warnings=1, infos=0)
        assert result.ok is False


class TestScaffoldConfig:
    def test_defaults(self) -> None:
        config = ScaffoldConfig(name="test-skill")
        assert config.skill_type == "basic"
        assert config.output_dir == "."
