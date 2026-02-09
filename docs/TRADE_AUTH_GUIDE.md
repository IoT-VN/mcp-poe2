# Trade Authentication Guide

This guide explains how to authenticate with the Path of Exile 2 trade site to enable real-time item searches.

## Overview

The MCP server provides two methods for trade authentication:

1. **Playwright** (Default) - Python-based browser automation
2. **agent-browser** (Alternative) - Node.js-based browser automation

Both methods achieve the same result: extracting the `POESESSID` cookie from pathofexile.com and saving it to your `.env` file.

---

## Method 1: Playwright (Recommended)

### Installation

```bash
pip install playwright
playwright install chromium
```

### Usage

1. Call the MCP tool from your AI assistant:
   ```
   Use setup_trade_auth tool
   ```

2. A browser window will open to https://www.pathofexile.com/trade

3. Log in with your Path of Exile account

4. Wait for the "SUCCESS" message (cookie is captured automatically)

5. **Restart the MCP server** for the cookie to take effect

### Options

- `headless: true` - Run without visible browser (not recommended for first use)

---

## Method 2: agent-browser CLI

### Prerequisites

- Node.js 16+ installed
- npm (comes with Node.js)

### Installation

```bash
npm install -g agent-browser
agent-browser install
```

### Usage

1. Call the MCP tool from your AI assistant:
   ```
   Use setup_trade_auth_browser tool
   ```

2. Optional parameters:
   - `session_name`: Custom session name (default: "poe2-trade-auth")
   - `timeout_seconds`: Login timeout (default: 300 seconds)

3. Browser opens to pathofexile.com - log in as normal

4. Cookie is captured and saved automatically

5. **Restart the MCP server**

---

## Which Method Should I Use?

| Feature | Playwright | agent-browser |
|---------|-----------|---------------|
| Installation | `pip install playwright` | `npm install -g agent-browser` |
| Browser | Chromium (auto-downloaded) | Chromium (auto-downloaded) |
| Speed | Slightly slower startup | Faster startup |
| Dependencies | Python only | Node.js + npm required |
| Best for | Most users | Users with Node.js already installed |

**Recommendation**: Use Playwright unless you already have Node.js installed and prefer CLI tools.

---

## After Authentication

Once authenticated, you can use the `search_trade_items` tool:

```json
{
  "league": "Abyss",
  "character_needs": {
    "missing_resistances": {"fire": 50, "cold": 30},
    "needs_es": true,
    "item_slots": ["ring", "belt"]
  },
  "max_price_chaos": 100
}
```

---

## Troubleshooting

### "POESESSID not found"

**Cause**: Not logged in when cookie was checked

**Solution**:
1. Re-run the auth tool
2. Make sure to complete login on pathofexile.com
3. Wait for "SUCCESS" message before closing browser

### "Timeout waiting for login"

**Cause**: Login took longer than timeout (default 5 minutes)

**Solution**:
1. Re-run with longer timeout: `timeout_seconds: 600`
2. Log in faster, or
3. Check your internet connection

### "agent-browser not found" / "playwright not found"

**Cause**: Package not installed or not in PATH

**Solution**:
```bash
# For Playwright
pip install playwright
playwright install chromium

# For agent-browser
npm install -g agent-browser
agent-browser install
```

### "Trade search still fails after auth"

**Cause**: MCP server hasn't reloaded the cookie

**Solution**: Restart the MCP server completely

### "Cookie expires quickly"

**Cause**: PoE session cookies have limited lifetime

**Solution**: Re-run auth tool when needed. The cookie typically lasts several hours to days.

---

## Security Notes

- The `POESESSID` cookie grants access to your trade listings
- It's saved only to your local `.env` file
- Never share your `.env` file or commit it to version control
- The cookie expires naturally; re-authenticate when needed
- Both auth methods use local browser automation (no data sent to third parties)

---

## Manual Cookie Extraction (Fallback)

If automated methods fail:

1. Visit https://www.pathofexile.com/trade in your browser
2. Log in to your account
3. Press F12 → Application → Cookies
4. Find `POESESSID` and copy its value
5. Edit `.env` file in the project root:
   ```
   POESESSID=your_cookie_value_here
   ```
6. Restart MCP server

---

## Verifying Authentication

Use the `health_check` tool with `verbose: true` to verify:

```
Run health_check with verbose mode
```

Look for:
- ✓ Trade API initialized
- ✓ POESESSID configured

If you see "⚠ No POESESSID cookie configured", authentication failed or wasn't loaded.
