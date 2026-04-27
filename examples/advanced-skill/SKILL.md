# Web Search Skill

Search the web using DuckDuckGo and extract content from pages.

## When to Use

Use this skill when you need to find information on the web without API keys.

## Instructions

1. Use DuckDuckGo Lite for searches
2. Use web_fetch to extract page content
3. Return concise, relevant results

## Helper Functions

```python
def build_search_url(query: str) -> str:
    """Build a DuckDuckGo Lite search URL."""
    from urllib.parse import quote_plus
    return f"https://lite.duckduckgo.com/lite/?q={quote_plus(query)}"

def extract_results(html: str) -> list[dict]:
    """Extract search results from HTML."""
    import re
    results = []
    for m in re.finditer(r'<a[^>]+class="result-link"[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', html):
        results.append({"url": m.group(1), "title": m.group(2).strip()})
    return results
```

## Examples

```bash
# Search for Python tutorials
curl -s "https://lite.duckduckgo.com/lite/?q=python+tutorials"
```

## Constraints

- Rate limited to avoid blocking
- No API key required
