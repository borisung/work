#!/usr/bin/env bash
set -e

echo "==> Meltwater + Claude setup"

# Check Python
if ! command -v python3 &>/dev/null; then
  echo "Error: python3 not found. Install Python 3.9+ and try again."
  exit 1
fi

# Install Python dependencies
echo "==> Installing Python dependencies..."
pip install -r requirements.txt

# Create .env if it doesn't exist
if [ ! -f .env ]; then
  cp .env.example .env
  echo "==> Created .env from .env.example"
  echo "    Edit .env and fill in your MELTWATER_API_KEY and ANTHROPIC_API_KEY"
else
  echo "==> .env already exists, skipping"
fi

# Check Node.js for MCP option
if command -v npx &>/dev/null; then
  echo "==> Node.js/npx found: $(npx --version) — Claude Desktop MCP option is available"
else
  echo "    Note: npx not found. Install Node.js if you want to use the Claude Desktop MCP option."
fi

echo ""
echo "Done! Next steps:"
echo "  1. Edit .env with your API keys"
echo "  2. Run: python meltwater_claude.py"
echo "  3. (Optional) See claude_desktop_config.json to configure Claude Desktop"
