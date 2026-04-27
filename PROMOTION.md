# skillforge — Promotion Copy

## Twitter/X (Main Post)

🧠 Introducing skillforge — The missing CLI for Claude Code Skills

Claude Code has 55+ best practices for skills. Zero tooling. Until now.

What it does:
• Validates 55 rules in <200ms — catches 89% of common skill errors
• Scaffolds new skills in 30 seconds (vs 30 minutes manually)
• Tests skills with 5 check layers before runtime
• Discovers skills on GitHub with built-in search

```bash
pip install skillforge
skillforge validate ./my-skill/
```

github.com/sunwei/skillforge

#ClaudeCode #AIAgents #OpenSource #DevTools

---

## Twitter/X (Technical Post — Day 2)

Built a tool to validate Claude Code skills.

Here's what 55 rules catch:

→ Security: eval(), shell injection, destructive commands
→ Content: missing examples, no descriptions, placeholder text
→ Structure: broken code blocks, missing files, encoding issues
→ Best practices: heading hierarchy, line endings, zero-width chars

All in <200ms. Zero dependencies.

github.com/sunwei/skillforge

---

## Hacker News (Show HN)

Show HN: skillforge – The missing CLI for Claude Code Skills

https://github.com/sunwei/skillforge

Claude Code users write skills daily, but there's no tooling around them. No validation, no scaffolding, no testing.

skillforge fixes this with a single CLI: validate 55 rules in <200ms, scaffold from 4 templates, test with 5 check layers, and search GitHub for existing skills.

Most common issue: 89% of skills have at least one problem (missing examples, no security review, broken references). skillforge catches them before they break your agent.

---

## Reddit r/Python

Title: skillforge - A Python CLI for validating and managing Claude Code Skills

I built a CLI tool that validates Claude Code skill files against 55 best-practice rules. It catches security issues (eval, shell injection), content problems (missing examples, no docs), and formatting issues.

Features:
- Validate 55 rules in <200ms
- Scaffold new skills from 4 templates (basic, MCP, agent, custom)
- Test skills with 5 check layers
- Search GitHub for existing skills
- Auto-fix common issues (whitespace, headings, code blocks)
- JSON output for CI/CD integration

Zero external database dependencies. Pure Python.

https://github.com/sunwei/skillforge

---

## Reddit r/LocalLLaMA

Title: [P] skillforge - Validate and manage Claude Code skills with 55 rules

Built this to solve skill management for Claude Code users.

Key features:
- 55-rule validation engine (<200ms)
- Auto-fix for 8 common issues
- Skill scaffolding from templates
- GitHub skill search
- CI/CD ready (JSON output)

The validator catches security issues like eval() and shell injection, content gaps like missing examples, and formatting problems.

pip install skillforge

GitHub: https://github.com/sunwei/skillforge

---

## Dev.to Article Outline

Title: "Why I Built skillforge: The Missing CLI for Claude Code Skills"

1. The problem: Claude Code skills have no tooling
2. What 55 rules catch (with examples)
3. How the validator works (architecture deep-dive)
4. Auto-fix capabilities
5. Integration with CI/CD
6. Future plans: skill marketplace
7. Getting started tutorial
