"""CLI entry point for skillforge."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from . import __version__
from .models import ScaffoldConfig
from .validator import SkillValidator
from .scaffold import SkillScaffold
from .registry import SkillRegistry
from .tester import SkillTester

console = Console()


@click.group()
@click.version_option(version=__version__, prog_name="skillforge")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
@click.option("--json", "json_output", is_flag=True, help="JSON output for scripting")
@click.pass_context
def main(ctx: click.Context, verbose: bool, json_output: bool) -> None:
    """skillforge — The missing CLI for Claude Code Skills."""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["json"] = json_output


@main.command()
@click.argument("path", default=".", type=click.Path(exists=True))
@click.option("--strict", is_flag=True, help="Treat warnings as errors")
@click.option("--fix", is_flag=True, help="Auto-fix fixable issues")
@click.pass_context
def validate(ctx: click.Context, path: str, strict: bool, fix: bool) -> None:
    """Validate a Claude Code skill directory."""
    skill_dir = Path(path).resolve()
    verbose = ctx.obj.get("verbose", False)
    json_out = ctx.obj.get("json", False)

    validator = SkillValidator(strict=strict)
    result = validator.validate(skill_dir)

    if fix:
        fixes = validator.fix(skill_dir)
        if fixes:
            console.print(f"\n[green]✅ Auto-fixed {len(fixes)} issue(s):[/green]")
            for f in fixes:
                console.print(f"  • {f}")
            # Re-validate after fixes
            result = validator.validate(skill_dir)

    if json_out:
        click.echo(json.dumps({
            "passed": result.passed,
            "errors": result.errors,
            "warnings": result.warnings,
            "infos": result.infos,
            "ok": result.ok,
            "issues": [i.model_dump() for i in result.issues],
        }, indent=2))
        return

    # Pretty output
    console.print(f"\n[bold]🔍 Validating skill:[/bold] {skill_dir.name}\n")

    for issue in result.issues:
        if issue.severity == "error":
            icon = "❌"
            style = "red"
        elif issue.severity == "warning":
            icon = "⚠️ "
            style = "yellow"
        else:
            icon = "ℹ️ "
            style = "dim"

        line_ref = f":{issue.line}" if issue.line else ""
        console.print(f"  {icon} [{style}]{issue.rule_id}[/{style}]{line_ref}: {issue.message}")
        if verbose and issue.fix_suggestion:
            console.print(f"     💡 {issue.fix_suggestion}", style="dim")

    console.print()
    status = (
        f"[green]✅ {result.passed} passed[/green]"
        if result.ok
        else f"[red]❌ {result.errors} error(s)[/red]"
    )
    warn_str = f"[yellow]⚠️  {result.warnings} warning(s)[/yellow]" if result.warnings else ""
    info_str = f"[dim]ℹ️  {result.infos} info[/dim]" if result.infos else ""

    parts = [s for s in [status, warn_str, info_str] if s]
    console.print("  " + " • ".join(parts))
    console.print()

    if strict and result.warnings > 0:
        sys.exit(1)
    elif not result.ok:
        sys.exit(1)


@main.command()
@click.argument("name")
@click.option("--type", "skill_type", type=click.Choice(["basic", "mcp", "agent", "custom"]), default="basic")
@click.option("--author", default="", help="Author name")
@click.option("--description", "-d", default="", help="Short description")
@click.option("--output", "-o", default=".", help="Output directory")
@click.pass_context
def init(ctx: click.Context, name: str, skill_type: str, author: str, description: str, output: str) -> None:
    """Create a new skill from a template."""
    json_out = ctx.obj.get("json", False)

    config = ScaffoldConfig(
        name=name,
        skill_type=skill_type,
        author=author,
        description=description,
        output_dir=output,
    )

    scaffold = SkillScaffold()
    skill_dir = scaffold.create(config)

    if json_out:
        click.echo(json.dumps({
            "name": name,
            "path": str(skill_dir),
            "type": skill_type,
        }, indent=2))
        return

    console.print(f"\n[green]✅ Created skill:[/green] {name}\n")
    console.print(f"  📁 {skill_dir}")
    console.print(f"  📄 SKILL.md")
    console.print(f"  📋 .skillforge.json")
    console.print(f"  📂 examples/usage.md")
    console.print()
    console.print(f"  [dim]Next: edit SKILL.md to customize your skill[/dim]")
    console.print(f"  [dim]Then: skillforge validate {skill_dir}[/dim]\n")


@main.command()
@click.argument("path", default=".", type=click.Path(exists=True))
@click.option("--verbose", "-v", is_flag=True, help="Show detailed check results")
@click.pass_context
def test(ctx: click.Context, path: str, verbose: bool) -> None:
    """Test a skill directory (validation + additional checks)."""
    json_out = ctx.obj.get("json", False)

    tester = SkillTester(verbose=verbose)
    result = tester.test(path)

    if json_out:
        click.echo(json.dumps({
            "skill_path": result.skill_path,
            "passed": result.passed,
            "total": result.total,
            "success": result.success,
            "checks": [
                {"name": c.name, "passed": c.passed, "message": c.message}
                for c in result.checks
            ],
        }, indent=2))
        return

    console.print(f"\n[bold]🧪 Testing skill:[/bold] {result.skill_path}\n")

    for check in result.checks:
        icon = "✅" if check.passed else "❌"
        console.print(f"  {icon} {check.name}: {check.message}")

    console.print()
    if result.success:
        console.print(f"[green]✅ All {result.total} checks passed[/green]\n")
    else:
        console.print(f"[red]❌ {result.total - result.passed}/{result.total} checks failed[/red]\n")
        sys.exit(1)


@main.command()
@click.argument("query")
@click.option("--limit", "-n", default=10, help="Max results")
@click.pass_context
def search(ctx: click.Context, query: str, limit: int) -> None:
    """Search for skills on GitHub."""
    json_out = ctx.obj.get("json", False)

    registry = SkillRegistry()
    results = registry.search(query, limit=limit)

    if json_out:
        click.echo(json.dumps(results, indent=2))
        return

    if not results:
        console.print(f"\n[yellow]No skills found for: {query}[/yellow]\n")
        return

    console.print(f"\n[bold]🔍 Skills matching:[/bold] {query}\n")

    table = Table(show_header=True, header_style="bold")
    table.add_column("Name")
    table.add_column("Description", max_width=50)
    table.add_column("Stars", justify="right")
    table.add_column("Language")

    for r in results:
        table.add_row(
            r["name"],
            r["description"][:50] + "…" if len(r["description"]) > 50 else r["description"],
            r["stars"],
            r["language"],
        )

    console.print(table)
    console.print()


@main.command(name="list")
@click.option("--dir", "-d", "skills_dir", default=None, help="Skills directory to scan")
@click.pass_context
def list_skills(ctx: click.Context, skills_dir: str | None) -> None:
    """List locally installed skills."""
    json_out = ctx.obj.get("json", False)

    registry = SkillRegistry()
    installed = registry.list_installed(skills_dir)

    if json_out:
        click.echo(json.dumps(installed, indent=2))
        return

    if not installed:
        console.print("\n[yellow]No skills found in common locations[/yellow]")
        console.print("[dim]Searched: ~/.claude/skills, ~/.openclaw/skills, ./skills[/dim]\n")
        return

    console.print(f"\n[bold]📦 Installed skills:[/bold] {len(installed)}\n")

    for s in installed:
        console.print(f"  • [bold]{s['name']}[/bold] — {s['description'][:60]}")
        console.print(f"    [dim]{s['path']}[/dim]")

    console.print()


@main.command()
@click.argument("name")
@click.pass_context
def info(ctx: click.Context, name: str) -> None:
    """Show info about a skill (from GitHub)."""
    json_out = ctx.obj.get("json", False)

    registry = SkillRegistry()
    result = registry.info(name)

    if json_out:
        click.echo(json.dumps(result, indent=2) if result else "{}")
        return

    if not result:
        console.print(f"\n[yellow]Skill not found: {name}[/yellow]\n")
        return

    console.print(Panel(
        f"[bold]{result['name']}[/bold]\n\n"
        f"{result['description']}\n\n"
        f"⭐ {result['stars']} stars • {result['language']}\n"
        f"🔗 {result['url']}",
        title="Skill Info",
    ))


@main.command(name="templates")
@click.pass_context
def list_templates_cmd(ctx: click.Context) -> None:
    """List available skill templates."""
    scaffold = SkillScaffold()
    templates = scaffold.list_templates()

    console.print("\n[bold]📋 Available templates:[/bold]\n")
    for t in templates:
        console.print(f"  • [bold]{t['name']}[/bold] — {t['description']}")
    console.print()


if __name__ == "__main__":
    main()
