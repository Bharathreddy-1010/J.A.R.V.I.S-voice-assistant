import re
import urllib.parse
from typing import Any, Dict, List, Optional
import requests
from engine.tools.base import Tool, ToolCategory, ToolResult, PermissionLevel
from engine.tools.registry import tool_registry


class SearchWebTool(Tool):
    def __init__(self):
        super().__init__(
            name="search_web",
            description="Searches the web and returns real top results with titles, snippets, and URLs.",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query or question."}
                },
                "required": ["query"]
            },
            category=ToolCategory.BROWSER,
            permission_level=PermissionLevel.READ
        )

    def execute(self, query: str, **kwargs) -> ToolResult:
        try:
            url = "https://lite.duckduckgo.com/lite/"
            headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Content-Type": "application/x-www-form-urlencoded"
            }
            res = requests.post(url, data={"q": query}, headers=headers, timeout=8)
            if res.status_code == 200:
                html = res.text
                links = re.findall(r'<a[^>]+href=[\'\"]([^\'\"]+)[\'\"][^>]*class=[\'\"]result-link[\'\"][^>]*>(.*?)</a>', html)
                raw_snippets = re.findall(r'<td[^>]+class=[\'\"]result-snippet[\'\"][^>]*>(.*?)</td>', html, re.DOTALL)

                results = []
                for i in range(min(5, len(links))):
                    title = re.sub('<[^<]+?>', '', links[i][1]).strip()
                    raw_url = links[i][0]
                    snippet = re.sub('<[^<]+?>', '', raw_snippets[i]).strip() if i < len(raw_snippets) else ""
                    results.append({"title": title, "url": raw_url, "snippet": snippet})

                if results:
                    summary = [f"{i+1}. {r['title']} - {r['snippet'][:90]} ({r['url']})" for i, r in enumerate(results)]
                    return ToolResult(
                        True,
                        self.name,
                        data={"results": results},
                        message=f"Search results for '{query}':\n" + "\n".join(summary)
                    )

            return ToolResult(False, self.name, error=f"No web search results found for '{query}'.")
        except Exception as e:
            return ToolResult(False, self.name, error=f"Search failed: {str(e)}")


class ReadWebPageTool(Tool):
    def __init__(self):
        super().__init__(
            name="read_web_page",
            description="Fetches and extracts clean, readable text from any website URL.",
            parameters={
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Website URL to read."}
                },
                "required": ["url"]
            },
            category=ToolCategory.BROWSER,
            permission_level=PermissionLevel.READ
        )

    def execute(self, url: str, **kwargs) -> ToolResult:
        try:
            target_url = url.strip()
            if not target_url.startswith("http"):
                target_url = "https://" + target_url

            headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            res = requests.get(target_url, headers=headers, timeout=10)
            if res.status_code == 200:
                html = res.text
                # Strip scripts and styles
                cleaned = re.sub(r'<(script|style).*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
                # Strip tags
                text = re.sub(r'<[^>]+>', ' ', cleaned)
                # Clean whitespace
                text = re.sub(r'\s+', ' ', text).strip()
                preview = text[:1200]
                return ToolResult(
                    True,
                    self.name,
                    data={"url": target_url, "text": text[:5000]},
                    message=f"Extracted content from {target_url}:\n{preview}..."
                )
            return ToolResult(False, self.name, error=f"HTTP status {res.status_code} while fetching {target_url}")
        except Exception as e:
            return ToolResult(False, self.name, error=f"Failed to read page: {str(e)}")


def register_browser_tools():
    """Register browser tools."""
    tool_registry.register(SearchWebTool())
    tool_registry.register(ReadWebPageTool())
