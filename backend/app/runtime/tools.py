import json, httpx
from datetime import datetime
from langchain_core.tools import tool

@tool
def web_search(query: str) -> str:
    """Search the web using DuckDuckGo."""
    try:
        url = f"https://api.duckduckgo.com/?q={query}&format=json&no_redirect=1&no_html=1"
        with httpx.Client(timeout=10) as c:
            r = c.get(url)
        d = r.json()
        text = d.get("AbstractText", "") or "\n".join(
            t.get("Text", "") for t in d.get("RelatedTopics", [])[:3] if "Text" in t
        )
        return text[:1000] or "No results."
    except Exception as e:
        return f"Error: {e}"

@tool
def get_current_time() -> str:
    """Return current UTC time."""
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

@tool
def http_get(url: str) -> str:
    """GET request to a URL, returns body truncated to 2000 chars."""
    try:
        with httpx.Client(timeout=15, follow_redirects=True) as c:
            r = c.get(url)
        return r.text[:2000]
    except Exception as e:
        return f"Error: {e}"

@tool
def http_post(url: str, body_json: str) -> str:
    """POST request with JSON body string."""
    try:
        with httpx.Client(timeout=15) as c:
            r = c.post(url, json=json.loads(body_json))
        return r.text[:2000]
    except Exception as e:
        return f"Error: {e}"

@tool
def calculate(expression: str) -> str:
    """Evaluate a basic math expression."""
    try:
        allowed = set("0123456789+-*/()., ")
        if not all(ch in allowed for ch in expression):
            return "Only basic arithmetic allowed."
        return str(eval(expression, {"__builtins__": {}}))
    except Exception as e:
        return f"Error: {e}"

@tool
def format_data(data: str, format_type: str) -> str:
    """Format data as json or list."""
    try:
        if format_type == "json":
            return json.dumps(json.loads(data), indent=2)
        if format_type == "list":
            items = json.loads(data) if data.startswith("[") else data.split(",")
            return "\n".join(f"- {i.strip()}" for i in items)
        return data
    except Exception as e:
        return f"Error: {e}"

TOOL_REGISTRY = {
    "web_search": web_search,
    "get_current_time": get_current_time,
    "http_get": http_get,
    "http_post": http_post,
    "calculate": calculate,
    "format_data": format_data,
}

TOOL_DESCRIPTIONS = {
    "web_search": "Search the web for current information",
    "get_current_time": "Get current UTC date and time",
    "http_get": "Make GET requests to external APIs",
    "http_post": "Make POST requests to external APIs",
    "calculate": "Evaluate math expressions",
    "format_data": "Format and transform data",
}

def get_tools_for_agent(names: list[str]) -> list:
    return [TOOL_REGISTRY[n] for n in names if n in TOOL_REGISTRY]