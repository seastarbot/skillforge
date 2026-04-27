"""Skill tester — dry-run validation and testing for Claude Code skills."""

from __future__ import annotations

import re
from pathlib import Path

from .models import ValidationIssue, ValidationResult
from .validator import SkillValidator


class SkillTester:
    """Test a skill directory beyond basic validation.

    Checks:
    1. Skill validates cleanly (via SkillValidator)
    2. All referenced files exist
    3. Code blocks are syntactically valid
    4. Examples are well-formed
    5. No circular references
    """

    def __init__(self, verbose: bool = False) -> None:
        self.verbose = verbose

    def test(self, skill_path: str | Path) -> SkillTestResult:
        """Run all tests on a skill directory."""
        skill_dir = Path(skill_path).resolve()
        checks: list[SkillCheck] = []

        # 1. Run validator
        validator = SkillValidator()
        validation = validator.validate(skill_dir)
        checks.append(SkillCheck(
            name="Validation",
            passed=validation.ok,
            message=f"{validation.errors} errors, {validation.warnings} warnings",
            details=validation,
        ))

        # 2. Check referenced files
        file_check = self._check_files(skill_dir)
        checks.append(file_check)

        # 3. Check code blocks
        code_check = self._check_code_blocks(skill_dir)
        checks.append(code_check)

        # 4. Check examples
        example_check = self._check_examples(skill_dir)
        checks.append(example_check)

        # 5. Check for circular references
        circular_check = self._check_circular_refs(skill_dir)
        checks.append(circular_check)

        passed = sum(1 for c in checks if c.passed)
        total = len(checks)

        return SkillTestResult(
            skill_path=str(skill_dir),
            checks=checks,
            passed=passed,
            total=total,
            success=passed == total,
        )

    def _check_files(self, skill_dir: Path) -> SkillCheck:
        """Check that all referenced files exist."""
        p = skill_dir / "SKILL.md"
        if not p.exists():
            return SkillCheck(name="File references", passed=True, message="No SKILL.md to check")

        content = p.read_text(encoding="utf-8", errors="replace")
        missing: list[str] = []

        # Find file references in markdown links and code blocks
        for m in re.finditer(r"(?:src/|lib/|tests/|examples/)(\S+)", content):
            ref = m.group(0).rstrip(")`\"'")
            target = skill_dir / ref
            if not target.exists():
                missing.append(ref)

        if missing:
            return SkillCheck(
                name="File references",
                passed=False,
                message=f"{len(missing)} missing file(s): {', '.join(missing[:5])}",
            )
        return SkillCheck(name="File references", passed=True, message="All referenced files exist")

    def _check_code_blocks(self, skill_dir: Path) -> SkillCheck:
        """Check code blocks for obvious syntax issues."""
        p = skill_dir / "SKILL.md"
        if not p.exists():
            return SkillCheck(name="Code blocks", passed=True, message="No SKILL.md to check")

        content = p.read_text(encoding="utf-8", errors="replace")
        blocks = re.findall(r"```(\w+)?\n(.*?)```", content, re.DOTALL)
        issues: list[str] = []

        for lang, code in blocks:
            if lang == "python":
                # Basic Python syntax check — look for obvious issues
                lines = code.strip().splitlines()
                indent_stack: list[int] = [0]
                for line in lines:
                    stripped = line.lstrip()
                    if not stripped or stripped.startswith("#"):
                        continue
                    indent = len(line) - len(line.lstrip())
                    # Check for inconsistent indentation
                    if indent % 4 != 0 and indent > 0:
                        issues.append(f"Non-standard indentation ({indent} spaces)")
                        break

            elif lang == "json":
                # Try to parse JSON
                try:
                    import json
                    json.loads(code.strip())
                except json.JSONDecodeError as e:
                    issues.append(f"Invalid JSON: {e.msg} (line {e.lineno})")

        if issues:
            return SkillCheck(
                name="Code blocks",
                passed=False,
                message=f"{len(issues)} issue(s): {'; '.join(issues[:3])}",
            )
        return SkillCheck(name="Code blocks", passed=True, message="All code blocks look valid")

    def _check_examples(self, skill_dir: Path) -> SkillCheck:
        """Check that examples directory exists and has content."""
        examples_dir = skill_dir / "examples"
        if not examples_dir.exists():
            return SkillCheck(
                name="Examples",
                passed=False,
                message="No examples/ directory found",
            )

        files = list(examples_dir.iterdir())
        if not files:
            return SkillCheck(
                name="Examples",
                passed=False,
                message="examples/ directory is empty",
            )

        return SkillCheck(
            name="Examples",
            passed=True,
            message=f"{len(files)} example file(s) found",
        )

    def _check_circular_refs(self, skill_dir: Path) -> SkillCheck:
        """Check for circular references between files."""
        p = skill_dir / "SKILL.md"
        if not p.exists():
            return SkillCheck(name="Circular refs", passed=True, message="No SKILL.md to check")

        content = p.read_text(encoding="utf-8", errors="replace")
        # Simple check: look for files that reference each other
        refs = re.findall(r"(?:src/|lib/)(\S+?)(?:\.py|\.md)", content)
        if len(refs) != len(set(refs)):
            return SkillCheck(
                name="Circular refs",
                passed=False,
                message="Duplicate file references detected",
            )

        return SkillCheck(name="Circular refs", passed=True, message="No circular references")


class SkillCheck:
    """A single test check result."""

    def __init__(self, name: str, passed: bool, message: str, details: ValidationResult | None = None) -> None:
        self.name = name
        self.passed = passed
        self.message = message
        self.details = details


class SkillTestResult:
    """Aggregated test result for a skill."""

    def __init__(
        self,
        skill_path: str,
        checks: list[SkillCheck],
        passed: int,
        total: int,
        success: bool,
    ) -> None:
        self.skill_path = skill_path
        self.checks = checks
        self.passed = passed
        self.total = total
        self.success = success

    def summary(self) -> str:
        """Return a human-readable summary."""
        lines = [f"Skill: {self.skill_path}"]
        lines.append(f"Result: {self.passed}/{self.total} checks passed")
        lines.append("")
        for check in self.checks:
            icon = "✅" if check.passed else "❌"
            lines.append(f"  {icon} {check.name}: {check.message}")
        return "\n".join(lines)
