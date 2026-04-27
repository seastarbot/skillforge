"""Pydantic data models for skillforge."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SkillMetadata(BaseModel):
    """Metadata for a Claude Code skill."""

    name: str = Field(description="Skill name")
    description: str = Field(description="Short description of what the skill does")
    version: str = Field(default="0.1.0", description="Semantic version")
    author: str = Field(default="", description="Author name or email")
    tags: list[str] = Field(default_factory=list, description="Searchable tags")
    tools_used: list[str] = Field(default_factory=list, description="Tools referenced by the skill")
    files: list[str] = Field(default_factory=list, description="Files included in the skill")


class ValidationIssue(BaseModel):
    """A single validation issue found by the validator."""

    rule_id: str = Field(description="Rule identifier (e.g. S001)")
    category: str = Field(description="Rule category: structure, content, security, best-practice, performance")
    severity: str = Field(description="Severity: error, warning, info")
    message: str = Field(description="Human-readable description of the issue")
    file: str = Field(default="", description="Relative path to the file with the issue")
    line: int | None = Field(default=None, description="Line number (1-indexed) if applicable")
    fix_suggestion: str = Field(default="", description="Suggested fix")
    auto_fixable: bool = Field(default=False, description="Whether --fix can resolve this")


class ValidationResult(BaseModel):
    """Aggregated result from validating a skill."""

    passed: int = Field(description="Number of rules that passed")
    errors: int = Field(description="Number of error-level issues")
    warnings: int = Field(description="Number of warning-level issues")
    infos: int = Field(description="Number of info-level issues")
    issues: list[ValidationIssue] = Field(default_factory=list, description="All issues found")

    @property
    def ok(self) -> bool:
        """True if no errors were found."""
        return self.errors == 0


class ScaffoldConfig(BaseModel):
    """Configuration for generating a new skill scaffold."""

    name: str = Field(description="Skill name (kebab-case)")
    skill_type: str = Field(default="basic", description="Template type: basic, mcp, agent, custom")
    author: str = Field(default="", description="Author name")
    description: str = Field(default="", description="Short description")
    output_dir: str = Field(default=".", description="Parent directory for the new skill")
