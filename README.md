# Meltwater + Claude Integration

Two ways to connect Claude to your Meltwater account:

| | **Claude Desktop (MCP)** | **Python CLI** |
|---|---|---|
| Setup | Edit one JSON config file | `pip install` + `.env` |
| Usage | Chat in Claude Desktop app | Terminal chat loop |
| Requires | Node.js / npx | Python 3.9+ |

---

## Option A — Claude Desktop (MCP)

### Prerequisites
- [Claude Desktop](https://claude.ai/download) installed
- [Node.js](https://nodejs.org/) (v18+) — provides `npx`
- Your Meltwater API key

### Steps

1. **Open the Claude Desktop config file**

   | OS | Path |
   |---|---|
   | macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
   | Windows | `%APPDATA%\Claude\claude_desktop_config.json` |

   Or open Claude Desktop: **Settings > Developer > Edit Config**.

2. **Paste the server block** — copy the contents of [`claude_desktop_config.json`](./claude_desktop_config.json).
   If you already have other MCP servers, add only the `"meltwater": { ... }` block inside your existing `"mcpServers"` object.

3. **Replace `<your api key>`** with your Meltwater API key.

4. **Save the file, fully quit, and relaunch Claude Desktop.**

5. **Verify** by asking in a new conversation:
   > "What Meltwater searches do I have?"

---

## Option B — Python CLI

### Prerequisites
- Python 3.9+
- Meltwater API key
- Anthropic API key

### Setup

```bash
git clone <repo-url> && cd <repo-dir>
bash setup.sh
# then edit .env with your keys
python meltwater_claude.py
```

### Available tools

| Tool | What it does |
|---|---|
| `list_searches` | List all saved searches in your account |
| `get_search_analytics` | Mentions, reach, sentiment, geography over a date range |
| `create_one_time_export` | Export raw articles/posts as JSON or CSV |
| `get_usage_stats` | Check how many API calls you have made |

### Example prompts

- "How many mentions did my brand get last week?"
- "Show me the sentiment breakdown for search ID 12345 in January"
- "Export posts from my 'Competitors' search for Q1 as CSV"
- "How many API calls have I made in the last 30 days?"

---

## Files

| File | Purpose |
|---|---|
| `meltwater_claude.py` | Python CLI integration using the Anthropic SDK |
| `claude_desktop_config.json` | Claude Desktop MCP server config template |
| `requirements.txt` | Python dependencies |
| `.env.example` | Environment variable template — copy to `.env` |
| `setup.sh` | One-step install script |
| `verify_setup.py` | Checks your environment before running |
