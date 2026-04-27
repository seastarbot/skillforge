# MCP Calendar Skill

Manage calendar events through an MCP server integration.

## When to Use

Use this skill to create, list, and manage calendar events via MCP protocol.

## Setup

```bash
pip install mcp-calendar
mcp-calendar-server
```

## MCP Configuration

```json
{
  "mcpServers": {
    "calendar": {
      "command": "mcp-calendar-server",
      "args": ["--port", "8080"],
      "env": {}
    }
  }
}
```

## Available Tools

| Tool | Description |
|------|-------------|
| `calendar_list` | List upcoming events |
| `calendar_create` | Create a new event |
| `calendar_delete` | Delete an event |

## Examples

```bash
# List today's events
mcp-calendar list --today

# Create an event
mcp-calendar create --title "Meeting" --time "2026-01-01T10:00:00"
```
