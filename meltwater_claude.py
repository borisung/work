"""
Meltwater + Claude Integration
Claude acts as an intelligent assistant that can query your Meltwater data
using natural language. Just ask it anything about your searches, analytics,
or exports.
"""

import json
import os
import sys
from datetime import datetime, timedelta, timezone

import anthropic
import requests
from dotenv import load_dotenv

load_dotenv()

MELTWATER_API_KEY = os.getenv("MELTWATER_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
MELTWATER_BASE_URL = "https://api.meltwater.com"


# ── Meltwater API helpers ─────────────────────────────────────────────────────

def meltwater_get(path: str, params: dict = None) -> dict:
    headers = {"apikey": MELTWATER_API_KEY, "Accept": "application/json"}
    url = f"{MELTWATER_BASE_URL}{path}"
    resp = requests.get(url, headers=headers, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def meltwater_post(path: str, body: dict) -> dict:
    headers = {
        "apikey": MELTWATER_API_KEY,
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    url = f"{MELTWATER_BASE_URL}{path}"
    resp = requests.post(url, headers=headers, json=body, timeout=30)
    resp.raise_for_status()
    return resp.json()


# ── Tool implementations ──────────────────────────────────────────────────────

def list_searches() -> dict:
    """Return all saved searches in the Meltwater account."""
    return meltwater_get("/v3/searches")


def get_search_analytics(search_id: int, start_date: str, end_date: str,
                          dimension: str = "day", metric: str = "count") -> dict:
    """
    Run a custom analytics query against a saved search.

    Args:
        search_id: The numeric ID of the search.
        start_date: ISO 8601 start date, e.g. "2024-01-01T00:00:00Z"
        end_date:   ISO 8601 end date,   e.g. "2024-01-31T23:59:59Z"
        dimension:  "day", "source_country", "sentiment", "keyword", etc.
        metric:     "count" (number of mentions) or "reach"
    """
    body = {
        "start": start_date,
        "end": end_date,
        "tz": "UTC",
        "analysis": {
            "type": metric,
            "dimension": dimension,
            "limit": 50,
        },
    }
    return meltwater_post(f"/v3/analytics/{search_id}/custom", body)


def create_one_time_export(search_id: int, start_date: str, end_date: str,
                            fmt: str = "JSON") -> dict:
    """
    Create a one-time data export for a saved search.

    Args:
        search_id:  The numeric ID of the search.
        start_date: ISO 8601 start date.
        end_date:   ISO 8601 end date.
        fmt:        "JSON" or "CSV"
    """
    body = {
        "search_id": search_id,
        "start_date": start_date,
        "end_date": end_date,
        "format": fmt,
    }
    return meltwater_post("/v3/exports/one-time", body)


def get_usage_stats(period: str = "24hours") -> dict:
    """
    Return API usage statistics.

    Args:
        period: "24hours", "7days", "30days", or "12months"
    """
    return meltwater_get("/usage/me/requests", params={"period": period})


# ── Tool definitions for Claude ───────────────────────────────────────────────

TOOLS = [
    {
        "name": "list_searches",
        "description": (
            "List all saved searches in the Meltwater account. "
            "Returns each search's name and numeric ID. "
            "Always call this first if the user hasn't specified a search ID."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_search_analytics",
        "description": (
            "Run analytics on a saved Meltwater search. "
            "Returns aggregated metrics broken down by a dimension (e.g. day, sentiment, country). "
            "Use this to answer questions like 'how many mentions did X get?' or "
            "'what is the sentiment breakdown?' or 'show me reach over time'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "search_id": {
                    "type": "integer",
                    "description": "Numeric ID of the Meltwater saved search.",
                },
                "start_date": {
                    "type": "string",
                    "description": "Start of analysis window in ISO 8601 UTC, e.g. '2024-01-01T00:00:00Z'.",
                },
                "end_date": {
                    "type": "string",
                    "description": "End of analysis window in ISO 8601 UTC, e.g. '2024-01-31T23:59:59Z'.",
                },
                "dimension": {
                    "type": "string",
                    "description": (
                        "How to break down the data. Common values: "
                        "'day', 'sentiment', 'source_country', 'keyword', 'source_domain'."
                    ),
                    "default": "day",
                },
                "metric": {
                    "type": "string",
                    "description": "What to measure: 'count' (number of mentions) or 'reach'.",
                    "default": "count",
                },
            },
            "required": ["search_id", "start_date", "end_date"],
        },
    },
    {
        "name": "create_one_time_export",
        "description": (
            "Create a one-time export of raw mentions from a saved Meltwater search. "
            "Use this when the user wants to download or export actual articles/posts."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "search_id": {
                    "type": "integer",
                    "description": "Numeric ID of the Meltwater saved search.",
                },
                "start_date": {
                    "type": "string",
                    "description": "Export start date in ISO 8601 UTC.",
                },
                "end_date": {
                    "type": "string",
                    "description": "Export end date in ISO 8601 UTC.",
                },
                "fmt": {
                    "type": "string",
                    "description": "Export format: 'JSON' or 'CSV'.",
                    "default": "JSON",
                },
            },
            "required": ["search_id", "start_date", "end_date"],
        },
    },
    {
        "name": "get_usage_stats",
        "description": (
            "Return your Meltwater API usage statistics — how many API calls you've made."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "period": {
                    "type": "string",
                    "description": "Time period: '24hours', '7days', '30days', or '12months'.",
                    "default": "7days",
                },
            },
            "required": [],
        },
    },
]


# ── Tool dispatcher ───────────────────────────────────────────────────────────

def run_tool(name: str, inputs: dict) -> str:
    try:
        if name == "list_searches":
            result = list_searches()
        elif name == "get_search_analytics":
            result = get_search_analytics(**inputs)
        elif name == "create_one_time_export":
            result = create_one_time_export(**inputs)
        elif name == "get_usage_stats":
            result = get_usage_stats(**inputs)
        else:
            result = {"error": f"Unknown tool: {name}"}
        return json.dumps(result, indent=2)
    except requests.HTTPError as e:
        return json.dumps({
            "error": f"Meltwater API error {e.response.status_code}",
            "detail": e.response.text,
        })
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Main chat loop ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """\
You are a helpful Meltwater analyst assistant. You have access to tools that let you
query the user's Meltwater account: listing their saved searches, pulling analytics
(mention counts, sentiment, reach, geographic breakdown, etc.), and creating data exports.

When users ask about dates without specifying, default to the last 30 days.
Always present numbers clearly. If you get raw JSON back, summarise it in plain English
unless the user asked for raw data. Be concise and helpful.

Today's date in UTC is: {today}
""".format(today=datetime.now(timezone.utc).strftime("%Y-%m-%d"))


def chat():
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    messages = []

    print("\n🔍 Meltwater + Claude Assistant")
    print("   Ask anything about your Meltwater data. Type 'quit' to exit.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("Bye!")
            break

        messages.append({"role": "user", "content": user_input})

        # Agentic loop — Claude may call multiple tools before responding
        while True:
            response = client.messages.create(
                model="claude-opus-4-6",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            if response.stop_reason == "end_turn":
                # Claude is done — print the final text response
                for block in response.content:
                    if block.type == "text":
                        print(f"\nAssistant: {block.text}\n")
                messages.append({"role": "assistant", "content": response.content})
                break

            if response.stop_reason == "tool_use":
                # Execute each tool Claude requested
                messages.append({"role": "assistant", "content": response.content})
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        print(f"  [calling {block.name}...]", flush=True)
                        result = run_tool(block.name, block.input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        })
                messages.append({"role": "user", "content": tool_results})
                # Loop back so Claude can continue
                continue

            # Unexpected stop reason
            break


if __name__ == "__main__":
    missing = []
    if not MELTWATER_API_KEY:
        missing.append("MELTWATER_API_KEY")
    if not ANTHROPIC_API_KEY:
        missing.append("ANTHROPIC_API_KEY")
    if missing:
        print(f"Error: Missing environment variables: {', '.join(missing)}")
        print("Copy .env.example to .env and fill in your keys.")
        sys.exit(1)

    chat()
