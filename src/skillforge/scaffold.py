"""Scaffold new Claude Code skills from templates."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from .models import ScaffoldConfig

# ------------------------------------------------------------------
# Templates
# ------------------------------------------------------------------

BASIC_TEMPLATE = """# {name}

{description}

## When to Use

Use this skill when you need to {use_case}.

## Instructions

1. Step one
2. Step two
3. Step three

## Examples

```bash
# Example command
echo "Hello from {name}"
```

```python
# Example code
def main():
    print("Skill {name} is active")
```

## Constraints

- Requires Python 3.10+
- No external dependencies
"""

MCP_TEMPLATE = """# {name}

MCP server integration skill for {description}.

## When to Use

Connect to an MCP server to {use_case}.

## Setup

```bash
# Install dependencies
pip install {name}

# Start the MCP server
{safe_name}-server
```

## MCP Configuration

```json
{{
  "mcpServers": {{
    "{name}": {{
      "command": "{name}-server",
      "args": [],
      "env": {{}}
    }}
  }}
}}
```

## Available Tools

| Tool | Description |
|------|-------------|
| `{name}_query` | Query the server |
| `{name}_list` | List available resources |

## Examples

```bash
# Query via CLI
{safe_name}_query --input "test"
```
"""

AGENT_TEMPLATE = """# {name}

Multi-agent orchestration skill for {description}.

## When to Use

Coordinate multiple agents to {use_case}.

## Architecture

```
User → Orchestrator Agent
         ├── Worker Agent 1 (subtask A)
         ├── Worker Agent 2 (subtask B)
         └── Worker Agent 3 (subtask C)
```

## Agent Roles

### Orchestrator
- Receives the user request
- Breaks it into subtasks
- Dispatches to workers
- Aggregates results

### Workers
- Execute individual subtasks
- Report progress back to orchestrator
- Handle errors and retries

## Instructions

1. Initialize the orchestrator
2. Define subtask graph
3. Dispatch to workers
4. Collect and merge results

## Examples

```python
from {safe_name} import Orchestrator

orch = Orchestrator()
result = orch.run("Analyze this codebase for security issues")
```
"""

CUSTOM_TEMPLATE = """# {name}

{description}

## Overview

{description}

## Usage

Describe how to use this skill here.

## Notes

Add any additional notes.
"""


class SkillScaffold:
    """Generate new skill directories from templates."""

    TEMPLATES: dict[str, str] = {
        "basic": BASIC_TEMPLATE,
        "mcp": MCP_TEMPLATE,
        "agent": AGENT_TEMPLATE,
        "custom": CUSTOM_TEMPLATE,
    }

    def create(self, config: ScaffoldConfig) -> Path:
        """Create a new skill directory from a template.

        Returns the path to the created skill directory.
        """
        template = self.TEMPLATES.get(config.skill_type, BASIC_TEMPLATE)

        # Sanitize name for use in code
        safe_name = re.sub(r"[^a-zA-Z0-9]", "_", config.name).lower()

        content = template.format(
            name=config.name,
            description=config.description or f"A Claude Code skill called {config.name}",
            use_case=config.description or "extend Claude Code capabilities",
            safe_name=safe_name,
        )

        # Determine output directory
        output_base = Path(config.output_dir).resolve() if config.output_dir else Path.cwd()
        skill_dir = output_base / config.name
        skill_dir.mkdir(parents=True, exist_ok=True)

        # Write SKILL.md
        (skill_dir / "SKILL.md").write_text(content, encoding="utf-8")

        # Write .skillforge.json metadata
        import json

        metadata = {
            "name": config.name,
            "version": "0.1.0",
            "type": config.skill_type,
            "author": config.author,
            "description": config.description,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        (skill_dir / ".skillforge.json").write_text(
            json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
        )

        # Create examples directory
        examples_dir = skill_dir / "examples"
        examples_dir.mkdir(exist_ok=True)
        (examples_dir / "usage.md").write_text(
            f"# Usage Examples for {config.name}\n\nAdd examples here.\n",
            encoding="utf-8",
        )

        return skill_dir

    def list_templates(self) -> list[dict[str, str]]:
        """List available templates with descriptions."""
        return [
            {"name": "basic", "description": "Simple skill with instructions and examples"},
            {"name": "mcp", "description": "MCP server integration skill"},
            {"name": "agent", "description": "Multi-agent orchestration skill"},
            {"name": "custom", "description": "Minimal blank template"},
        ]
