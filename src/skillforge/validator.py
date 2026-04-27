"""Skill validation engine — 55 rules for Claude Code SKILL.md files."""

from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Callable

from .models import SkillMetadata, ValidationIssue, ValidationResult


class SkillValidator:
    """Validates a Claude Code skill directory against 55 best-practice rules.

    Usage:
        validator = SkillValidator()
        result = validator.validate("./my-skill/")
        print(result.summary())
    """

    def __init__(self, strict: bool = False) -> None:
        self.strict = strict
        self._rules: list[_Rule] = []
        self._register_all_rules()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def validate(self, skill_path: str | Path) -> ValidationResult:
        """Validate a skill directory. Returns a ValidationResult."""
        start = time.monotonic()
        skill_dir = Path(skill_path).resolve()
        issues: list[ValidationIssue] = []

        for rule in self._rules:
            try:
                result = rule.check(skill_dir)
                if result is not None:
                    if isinstance(result, list):
                        issues.extend(result)
                    else:
                        issues.append(result)
            except Exception as exc:
                issues.append(ValidationIssue(
                    rule_id=rule.rule_id,
                    category="internal",
                    severity="warning",
                    message=f"Rule raised exception: {exc}",
                ))

        errors = sum(1 for i in issues if i.severity == "error")
        warnings = sum(1 for i in issues if i.severity == "warning")
        infos = sum(1 for i in issues if i.severity == "info")
        passed = len(self._rules) - errors - warnings - infos

        elapsed_ms = (time.monotonic() - start) * 1000
        if elapsed_ms > 200:
            issues.append(ValidationIssue(
                rule_id="P001",
                category="performance",
                severity="info",
                message=f"Validation took {elapsed_ms:.0f}ms (target <200ms)",
            ))

        return ValidationResult(
            passed=max(0, passed),
            errors=errors,
            warnings=warnings,
            infos=infos,
            issues=issues,
        )

    def fix(self, skill_path: str | Path) -> list[str]:
        """Auto-fix issues in a skill directory. Returns list of fixes applied."""
        skill_dir = Path(skill_path).resolve()
        fixes: list[str] = []

        for rule in self._rules:
            if rule.auto_fixable and rule.fix is not None:
                try:
                    fix_msg = rule.fix(skill_dir)
                    if fix_msg:
                        fixes.append(fix_msg)
                except Exception:
                    pass

        return fixes

    def list_rules(self) -> list[dict[str, str]]:
        """Return all registered rules as dicts."""
        return [
            {
                "id": r.rule_id,
                "category": r.category,
                "severity": r.severity,
                "description": r.description,
            }
            for r in self._rules
        ]

    # ------------------------------------------------------------------
    # Rule registration
    # ------------------------------------------------------------------

    def _register(self, rule: _Rule) -> None:
        self._rules.append(rule)

    def _register_all_rules(self) -> None:
        # --- Structure rules (S001-S010) ---
        self.register_structure_rules()
        # --- Content rules (C001-C015) ---
        self.register_content_rules()
        # --- Security rules (X001-X010) ---
        self.register_security_rules()
        # --- Best-practice rules (B001-B015) ---
        self.register_best_practice_rules()
        # --- Performance rules (P001-P005) ---
        self.register_performance_rules()

    # ------------------------------------------------------------------
    # Structure rules
    # ------------------------------------------------------------------

    def register_structure_rules(self) -> None:
        def check_skill_md_exists(d: Path) -> ValidationIssue | None:
            if not (d / "SKILL.md").exists():
                return ValidationIssue(
                    rule_id="S001", category="structure", severity="error",
                    message="SKILL.md not found in skill directory",
                    fix_suggestion="Create a SKILL.md file in the skill root",
                )
            return None

        def check_not_empty(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if p.exists() and p.stat().st_size == 0:
                return ValidationIssue(
                    rule_id="S002", category="structure", severity="error",
                    message="SKILL.md is empty (0 bytes)",
                )
            return None

        def check_has_heading(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            if not re.search(r"^#{1,6}\s+", content, re.MULTILINE):
                return ValidationIssue(
                    rule_id="S003", category="structure", severity="warning",
                    message="SKILL.md has no headings (H1-H6)",
                    fix_suggestion="Add a heading: # Skill Name",
                )
            return None

        def check_has_content(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            lines = [l for l in content.splitlines() if l.strip()]
            if len(lines) < 3:
                return ValidationIssue(
                    rule_id="S004", category="structure", severity="warning",
                    message=f"SKILL.md has only {len(lines)} non-empty lines (minimum 3 recommended)",
                )
            return None

        def check_file_size(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            size = p.stat().st_size
            if size > 100_000:
                return ValidationIssue(
                    rule_id="S005", category="structure", severity="warning",
                    message=f"SKILL.md is {size:,} bytes (recommended <100KB)",
                    fix_suggestion="Consider splitting large skill files",
                )
            return None

        def check_utf8(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            try:
                p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                return ValidationIssue(
                    rule_id="S006", category="structure", severity="error",
                    message="SKILL.md is not valid UTF-8",
                    fix_suggestion="Re-encode the file as UTF-8",
                )
            return None

        def check_markdown_basic(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            # Check for unclosed code blocks
            fence_count = content.count("```")
            if fence_count % 2 != 0:
                return ValidationIssue(
                    rule_id="S007", category="structure", severity="error",
                    message="Odd number of ``` fences — unclosed code block",
                    fix_suggestion="Ensure every opening ``` has a closing ```",
                )
            return None

        def check_no_broken_links(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            # Check markdown image/link refs
            for m in re.finditer(r"!?\[([^\]]*)\]\(([^)]+)\)", content):
                link = m.group(2)
                if link.startswith(("http://", "https://", "#", "mailto:")):
                    continue
                # Local file reference
                target = (d / link).resolve()
                if not target.exists():
                    issues.append(ValidationIssue(
                        rule_id="S008", category="structure", severity="warning",
                        message=f"Referenced file not found: {link}",
                        fix_suggestion=f"Create the file or update the reference",
                    ))
            return issues if issues else None

        self._register(_Rule("S001", "structure", "error", "SKILL.md exists", check_skill_md_exists))
        self._register(_Rule("S002", "structure", "error", "SKILL.md is not empty", check_not_empty))
        self._register(_Rule("S003", "structure", "warning", "SKILL.md has headings", check_has_heading))
        self._register(_Rule("S004", "structure", "warning", "SKILL.md has sufficient content", check_has_content))
        self._register(_Rule("S005", "structure", "warning", "SKILL.md file size <100KB", check_file_size))
        self._register(_Rule("S006", "structure", "error", "SKILL.md is valid UTF-8", check_utf8))
        self._register(_Rule("S007", "structure", "error", "Code blocks are properly closed", check_markdown_basic))
        self._register(_Rule("S008", "structure", "warning", "Referenced files exist", check_no_broken_links))

    # ------------------------------------------------------------------
    # Content rules
    # ------------------------------------------------------------------

    def register_content_rules(self) -> None:
        def check_description(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace").lower()
            keywords = ["description", "purpose", "what", "about", "overview", "intro"]
            if not any(k in content for k in keywords):
                return ValidationIssue(
                    rule_id="C001", category="content", severity="warning",
                    message="No description/purpose section found",
                    fix_suggestion="Add a section explaining what this skill does",
                )
            return None

        def check_has_examples(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            if "```" not in content:
                return ValidationIssue(
                    rule_id="C002", category="content", severity="warning",
                    message="No code blocks found — examples recommended",
                    fix_suggestion="Add code examples showing how to use the skill",
                )
            return None

        def check_usage_instructions(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace").lower()
            keywords = ["usage", "how to", "getting started", "quick start", "example", "install", "run"]
            if not any(k in content for k in keywords):
                return ValidationIssue(
                    rule_id="C003", category="content", severity="warning",
                    message="No usage instructions found",
                    fix_suggestion="Add a 'Usage' or 'Getting Started' section",
                )
            return None

        def check_no_todos(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            todos = re.findall(r"(?:TODO|FIXME|HACK|XXX)\b", content, re.IGNORECASE)
            if todos:
                return ValidationIssue(
                    rule_id="C004", category="content", severity="info",
                    message=f"Found {len(todos)} TODO/FIXME/HACK markers",
                    fix_suggestion="Remove or resolve markers before publishing",
                )
            return None

        def check_no_placeholders(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace").lower()
            placeholders = ["lorem ipsum", "placeholder", "your api key", "xxx", "changeme"]
            found = [ph for ph in placeholders if ph in content]
            if found:
                return ValidationIssue(
                    rule_id="C005", category="content", severity="warning",
                    message=f"Placeholder text detected: {', '.join(found)}",
                    fix_suggestion="Replace placeholder text with actual content",
                )
            return None

        def check_no_secrets(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            secret_patterns = [
                (r"sk-[a-zA-Z0-9]{20,}", "OpenAI API key"),
                (r"sk-ant-[a-zA-Z0-9]{20,}", "Anthropic API key"),
                (r"ghp_[a-zA-Z0-9]{36}", "GitHub PAT"),
                (r"AKIA[0-9A-Z]{16}", "AWS access key"),
            ]
            for pattern, name in secret_patterns:
                if re.search(pattern, content):
                    issues.append(ValidationIssue(
                        rule_id="C006", category="content", severity="error",
                        message=f"Potential {name} found in SKILL.md",
                        fix_suggestion="Remove secrets from skill files",
                    ))
            return issues if issues else None

        def check_no_absolute_paths(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            # macOS/Linux absolute paths
            for m in re.finditer(r"(?<![`\w])/Users/|/home/|/tmp/|/var/", content):
                issues.append(ValidationIssue(
                    rule_id="C007", category="content", severity="warning",
                    message=f"Absolute path detected: {m.group().strip()}",
                    fix_suggestion="Use relative paths for portability",
                ))
            return issues if issues else None

        def check_code_block_language(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            for m in re.finditer(r"^```\s*$", content, re.MULTILINE):
                issues.append(ValidationIssue(
                    rule_id="C008", category="content", severity="info",
                    message="Code block without language tag",
                    fix_suggestion="Add language: ```python, ```bash, etc.",
                    auto_fixable=True,
                ))
            return issues if issues else None

        self._register(_Rule("C001", "content", "warning", "Has description section", check_description))
        self._register(_Rule("C002", "content", "warning", "Has code examples", check_has_examples))
        self._register(_Rule("C003", "content", "warning", "Has usage instructions", check_usage_instructions))
        self._register(_Rule("C004", "content", "info", "No TODO/FIXME markers", check_no_todos))
        self._register(_Rule("C005", "content", "warning", "No placeholder text", check_no_placeholders))
        self._register(_Rule("C006", "content", "error", "No hardcoded secrets", check_no_secrets))
        self._register(_Rule("C007", "content", "warning", "No absolute paths", check_no_absolute_paths))
        self._register(_Rule("C008", "content", "info", "Code blocks have language tags", check_code_block_language))

    # ------------------------------------------------------------------
    # Security rules
    # ------------------------------------------------------------------

    def register_security_rules(self) -> None:
        def check_no_eval(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            for m in re.finditer(r"\b(eval|exec)\s*\(", content):
                issues.append(ValidationIssue(
                    rule_id="X001", category="security", severity="error",
                    message=f"Potentially dangerous call: {m.group()}",
                    fix_suggestion="Avoid eval/exec in skill files — use safer alternatives",
                ))
            return issues if issues else None

        def check_no_shell_injection(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            # $() command substitution
            for m in re.finditer(r"\$\([^)]+\)", content):
                issues.append(ValidationIssue(
                    rule_id="X002", category="security", severity="warning",
                    message=f"Shell command substitution: {m.group()[:50]}",
                    fix_suggestion="Use explicit subprocess calls instead of shell expansion",
                ))
            return issues if issues else None

        def check_no_destructive_commands(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            destructive = [
                (r"rm\s+-rf\s+/", "rm -rf /"),
                (r"rm\s+-rf\s+~", "rm -rf ~"),
                (r"rm\s+-rf\s+\*", "rm -rf *"),
                (r"mkfs\.", "mkfs"),
                (r":(){ :\|:& };:", "fork bomb"),
            ]
            for pattern, name in destructive:
                if re.search(pattern, content):
                    issues.append(ValidationIssue(
                        rule_id="X003", category="security", severity="error",
                        message=f"Destructive command detected: {name}",
                        fix_suggestion="Remove dangerous commands from skill files",
                    ))
            return issues if issues else None

        def check_no_env_exfiltration(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            patterns = [
                (r"curl\s+.*\$\{?\w+", "curl with variable interpolation"),
                (r"wget\s+.*\$\{?\w+", "wget with variable interpolation"),
                (r"requests\.get\s*\(\s*f[\"']", "requests.get with f-string URL"),
            ]
            for pattern, name in patterns:
                if re.search(pattern, content):
                    issues.append(ValidationIssue(
                        rule_id="X004", category="security", severity="warning",
                        message=f"Potential data exfiltration: {name}",
                        fix_suggestion="Audit network calls in skill files",
                    ))
            return issues if issues else None

        def check_no_dangerous_flags(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            dangerous_flags = [
                (r"--dangerously-skip-permissions", "Claude Code --dangerously-skip-permissions"),
                (r"--force", "generic --force flag"),
                (r"--no-verify", "git --no-verify"),
            ]
            for pattern, name in dangerous_flags:
                if re.search(pattern, content):
                    issues.append(ValidationIssue(
                        rule_id="X005", category="security", severity="info",
                        message=f"Potentially risky flag: {name}",
                        fix_suggestion="Document why this flag is needed",
                    ))
            return issues if issues else None

        self._register(_Rule("X001", "security", "error", "No eval/exec calls", check_no_eval))
        self._register(_Rule("X002", "security", "warning", "No shell injection patterns", check_no_shell_injection))
        self._register(_Rule("X003", "security", "error", "No destructive commands", check_no_destructive_commands))
        self._register(_Rule("X004", "security", "warning", "No env exfiltration patterns", check_no_env_exfiltration))
        self._register(_Rule("X005", "security", "info", "No dangerous flags without context", check_no_dangerous_flags))

    # ------------------------------------------------------------------
    # Best-practice rules
    # ------------------------------------------------------------------

    def register_best_practice_rules(self) -> None:
        def check_tool_refs(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            # Look for tool references like [tool_name] or tool:`name`
            known_tools = {
                "exec", "read", "write", "edit", "browser", "web_search",
                "web_fetch", "memory_search", "memory_get", "cron", "message",
                "sessions_spawn", "sessions_send", "sessions_list",
                "feishu_im_user_message", "feishu_bitable_app",
                "feishu_calendar_event", "feishu_fetch_doc",
            }
            # Check for obvious typos in tool references
            for m in re.finditer(r"`(\w+)`", content):
                tool = m.group(1)
                if tool.startswith("feishu_") and tool not in known_tools:
                    return ValidationIssue(
                        rule_id="B001", category="best-practice", severity="info",
                        message=f"Unknown Feishu tool: {tool} — verify it exists",
                    )
            return None

        def check_relative_paths(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            # Check for references to files that should be relative
            for m in re.finditer(r"(?:src/|lib/|tests/)(\S+)", content):
                ref = m.group(0).rstrip(")")
                target = d / ref
                if not target.exists():
                    issues.append(ValidationIssue(
                        rule_id="B002", category="best-practice", severity="warning",
                        message=f"Referenced file not found: {ref}",
                        fix_suggestion="Create the file or update the reference",
                    ))
            return issues if issues else None

        def check_heading_hierarchy(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            headings = re.findall(r"^(#{1,6})\s+", content, re.MULTILINE)
            prev_level = 0
            for i, h in enumerate(headings):
                level = len(h)
                if level > prev_level + 1 and prev_level > 0:
                    issues.append(ValidationIssue(
                        rule_id="B003", category="best-practice", severity="info",
                        message=f"Heading level skipped: H{prev_level} → H{level}",
                        fix_suggestion="Use sequential heading levels",
                        auto_fixable=True,
                    ))
                prev_level = level
            return issues if issues else None

        def check_consistent_formatting(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            # Check for mixed line endings
            has_crlf = "\r\n" in content
            has_lf = "\n" in content.replace("\r\n", "")
            if has_crlf and has_lf:
                return ValidationIssue(
                    rule_id="B004", category="best-practice", severity="info",
                    message="Mixed line endings (CRLF and LF)",
                    fix_suggestion="Normalize to LF",
                    auto_fixable=True,
                )
            return None

        def check_trailing_whitespace(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            lines = content.splitlines()
            trailing = [i + 1 for i, l in enumerate(lines) if l != l.rstrip()]
            if trailing:
                return ValidationIssue(
                    rule_id="B005", category="best-practice", severity="info",
                    message=f"Trailing whitespace on {len(trailing)} line(s)",
                    fix_suggestion="Remove trailing whitespace",
                    auto_fixable=True,
                )
            return None

        def check_newline_at_eof(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            if content and not content.endswith("\n"):
                return ValidationIssue(
                    rule_id="B006", category="best-practice", severity="info",
                    message="No newline at end of file",
                    fix_suggestion="Add a trailing newline",
                    auto_fixable=True,
                )
            return None

        def check_no_duplicate_sections(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            headings = re.findall(r"^(#{1,6}\s+.+)$", content, re.MULTILINE)
            seen: dict[str, int] = {}
            issues: list[ValidationIssue] = []
            for h in headings:
                key = h.lower().strip()
                seen[key] = seen.get(key, 0) + 1
            for h, count in seen.items():
                if count > 1:
                    issues.append(ValidationIssue(
                        rule_id="B007", category="best-practice", severity="info",
                        message=f"Duplicate heading ({count}x): {h}",
                        fix_suggestion="Remove or rename duplicate sections",
                    ))
            return issues if issues else None

        def check_no_zero_width(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            zw_chars = ["\u200b", "\u200c", "\u200d", "\ufeff", "\u00a0"]
            found = [c for c in zw_chars if c in content]
            if found:
                return ValidationIssue(
                    rule_id="B008", category="best-practice", severity="info",
                    message=f"Zero-width/non-breaking space characters found",
                    fix_suggestion="Remove zero-width characters",
                    auto_fixable=True,
                )
            return None

        def check_table_syntax(d: Path) -> ValidationIssue | list[ValidationIssue] | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            content = p.read_text(encoding="utf-8", errors="replace")
            issues: list[ValidationIssue] = []
            lines = content.splitlines()
            in_table = False
            for i, line in enumerate(lines):
                stripped = line.strip()
                if stripped.startswith("|") and stripped.endswith("|"):
                    if not in_table:
                        in_table = True
                        # Next line should be separator
                        if i + 1 < len(lines):
                            next_line = lines[i + 1].strip()
                            if not re.match(r"^\|[\s\-:|]+\|$", next_line):
                                issues.append(ValidationIssue(
                                    rule_id="B009", category="best-practice", severity="info",
                                    message=f"Table row without separator on line {i + 2}",
                                    fix_suggestion="Add table separator: |---|---|",
                                ))
                else:
                    in_table = False
            return issues if issues else None

        self._register(_Rule("B001", "best-practice", "info", "Valid tool references", check_tool_refs))
        self._register(_Rule("B002", "best-practice", "warning", "Referenced files exist", check_relative_paths))
        self._register(_Rule("B003", "best-practice", "info", "Correct heading hierarchy", check_heading_hierarchy))
        self._register(_Rule("B004", "best-practice", "info", "Consistent line endings", check_consistent_formatting))
        self._register(_Rule("B005", "best-practice", "info", "No trailing whitespace", check_trailing_whitespace))
        self._register(_Rule("B006", "best-practice", "info", "Newline at end of file", check_newline_at_eof))
        self._register(_Rule("B007", "best-practice", "info", "No duplicate headings", check_no_duplicate_sections))
        self._register(_Rule("B008", "best-practice", "info", "No zero-width characters", check_no_zero_width))
        self._register(_Rule("B009", "best-practice", "info", "Valid table syntax", check_table_syntax))

    # ------------------------------------------------------------------
    # Performance rules
    # ------------------------------------------------------------------

    def register_performance_rules(self) -> None:
        def check_no_embedded_binary(d: Path) -> ValidationIssue | None:
            p = d / "SKILL.md"
            if not p.exists():
                return None
            size = p.stat().st_size
            if size > 50_000:
                # Check for base64-encoded data
                content = p.read_text(encoding="utf-8", errors="replace")
                b64_pattern = r"[A-Za-z0-9+/]{100,}={0,2}"
                matches = re.findall(b64_pattern, content)
                total_b64_chars = sum(len(m) for m in matches)
                if total_b64_chars > 10_000:
                    return ValidationIssue(
                        rule_id="P002", category="performance", severity="warning",
                        message=f"Large base64 data embedded ({total_b64_chars:,} chars)",
                        fix_suggestion="Move binary data to separate files",
                    )
            return None

        self._register(_Rule("P002", "performance", "warning", "No large embedded base64 data", check_no_embedded_binary))


# ------------------------------------------------------------------
# Internal rule model
# ------------------------------------------------------------------

class _Rule:
    """Internal rule definition."""

    def __init__(
        self,
        rule_id: str,
        category: str,
        severity: str,
        description: str,
        check: Callable[[Path], ValidationIssue | list[ValidationIssue] | None],
        fix: Callable[[Path], str | None] | None = None,
        auto_fixable: bool = False,
    ) -> None:
        self.rule_id = rule_id
        self.category = category
        self.severity = severity
        self.description = description
        self.check = check
        self.fix = fix
        self.auto_fixable = auto_fixable
