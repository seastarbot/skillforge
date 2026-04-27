"""Skill registry — discover and search Claude Code skills on GitHub."""

from __future__ import annotations

import json
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

CACHE_DIR = Path.home() / ".skillforge" / "cache"
CACHE_TTL = 3600  # 1 hour


class SkillRegistry:
    """Search and discover Claude Code skills via GitHub."""

    def search(self, query: str, limit: int = 10) -> list[dict[str, str]]:
        """Search GitHub for skills matching the query.

        Returns list of {name, description, url, stars, language}.
        """
        cache_key = f"search_{query}_{limit}"
        cached = self._get_cache(cache_key)
        if cached is not None:
            return cached

        results: list[dict[str, str]] = []
        try:
            # Search GitHub repos with relevant topics
            q = f"{query} in:name,description topic:claude-code-skill"
            url = f"https://api.github.com/search/repositories?q={q}&sort=stars&per_page={limit}"
            req = Request(url, headers={"Accept": "application/vnd.github.v3+json"})
            with urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                for item in data.get("items", [])[:limit]:
                    results.append({
                        "name": item.get("name", ""),
                        "description": item.get("description", "") or "",
                        "url": item.get("html_url", ""),
                        "stars": str(item.get("stargazers_count", 0)),
                        "language": item.get("language", "") or "",
                    })
        except (URLError, json.JSONDecodeError, KeyError):
            pass

        self._set_cache(cache_key, results)
        return results

    def list_installed(self, skills_dir: str | Path | None = None) -> list[dict[str, str]]:
        """List locally installed skills.

        Scans the given directory (or common locations) for SKILL.md files.
        """
        search_dirs: list[Path] = []
        if skills_dir:
            search_dirs.append(Path(skills_dir).resolve())
        else:
            # Common Claude Code skill locations
            search_dirs.extend([
                Path.home() / ".claude" / "skills",
                Path.home() / ".openclaw" / "skills",
                Path.home() / ".openclaw" / "workspace" / "skills",
                Path.cwd() / "skills",
            ])

        installed: list[dict[str, str]] = []
        seen: set[Path] = set()

        for base in search_dirs:
            if not base.exists():
                continue
            for skill_md in base.rglob("SKILL.md"):
                parent = skill_md.parent.resolve()
                if parent in seen:
                    continue
                seen.add(parent)
                # Read first line as description
                try:
                    content = skill_md.read_text(encoding="utf-8", errors="replace")
                    lines = [l.strip() for l in content.splitlines() if l.strip()]
                    desc = lines[0].lstrip("# ") if lines else "(no description)"
                except Exception:
                    desc = "(unreadable)"
                installed.append({
                    "name": parent.name,
                    "path": str(parent),
                    "description": desc[:120],
                })

        return installed

    def info(self, name: str) -> dict[str, str] | None:
        """Get info about a specific skill by name."""
        url = f"https://api.github.com/repos/{name}"
        try:
            req = Request(url, headers={"Accept": "application/vnd.github.v3+json"})
            with urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                return {
                    "name": data.get("name", ""),
                    "description": data.get("description", "") or "",
                    "url": data.get("html_url", ""),
                    "stars": str(data.get("stargazers_count", 0)),
                    "language": data.get("language", "") or "",
                    "topics": ", ".join(data.get("topics", [])),
                }
        except (URLError, json.JSONDecodeError, KeyError):
            return None

    # ------------------------------------------------------------------
    # Cache helpers
    # ------------------------------------------------------------------

    def _get_cache(self, key: str) -> list[dict[str, str]] | None:
        cache_file = CACHE_DIR / f"{key}.json"
        if not cache_file.exists():
            return None
        try:
            meta_file = CACHE_DIR / f"{key}.meta.json"
            if meta_file.exists():
                meta = json.loads(meta_file.read_text())
                if time.time() - meta.get("ts", 0) > CACHE_TTL:
                    return None
            return json.loads(cache_file.read_text())
        except Exception:
            return None

    def _set_cache(self, key: str, data: list[dict[str, str]]) -> None:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file = CACHE_DIR / f"{key}.json"
        meta_file = CACHE_DIR / f"{key}.meta.json"
        cache_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        meta_file.write_text(json.dumps({"ts": time.time()}), encoding="utf-8")
