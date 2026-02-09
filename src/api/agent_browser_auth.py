"""
agent-browser based trade authentication for PoE2 MCP Server.

This module provides an alternative to Playwright for extracting POESESSID
cookie from pathofexile.com using the agent-browser CLI.
"""

import asyncio
import json
import logging
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class AgentBrowserAuth:
    """
    Handles trade authentication using agent-browser CLI.
    
    Requires agent-browser to be installed:
        npm install -g agent-browser
        agent-browser install
    """
    
    def __init__(self, session_name: str = "poe2-trade-auth"):
        self.session_name = session_name
        self.base_dir = Path(__file__).parent.parent.parent
        self.env_file = self.base_dir / ".env"
        
    def is_available(self) -> bool:
        """Check if agent-browser CLI is installed."""
        return shutil.which("agent-browser") is not None
    
    async def setup_auth(self, timeout_seconds: int = 300) -> dict:
        """
        Set up trade authentication using agent-browser.
        
        Args:
            timeout_seconds: Maximum time to wait for login
            
        Returns:
            Dict with status, message, and POESESSID if successful
        """
        if not self.is_available():
            return {
                "success": False,
                "message": (
                    "❌ agent-browser not found!\n\n"
                    "**Installation Required:**\n"
                    "```bash\n"
                    "npm install -g agent-browser\n"
                    "agent-browser install\n"
                    "```\n\n"
                    "After installing, use this tool again.\n\n"
                    "**Note:** agent-browser downloads Chromium browser (one-time)"
                ),
                "poesessid": None
            }
        
        logger.info("Starting agent-browser authentication...")
        
        try:
            # Step 1: Open browser to trade site
            open_result = await self._run_command(
                ["agent-browser", "--session", self.session_name, "open", 
                 "https://www.pathofexile.com/trade2/search/poe2/Standard"],
                timeout=30
            )
            
            if open_result["returncode"] != 0:
                return {
                    "success": False,
                    "message": f"Failed to open browser: {open_result['stderr']}",
                    "poesessid": None
                }
            
            logger.info("Browser opened. Waiting for user login...")
            
            # Step 2: Poll for POESESSID cookie
            poesessid = await self._poll_for_cookie(timeout_seconds)
            
            if not poesessid:
                # Close browser on timeout
                await self._run_command(
                    ["agent-browser", "--session", self.session_name, "close"],
                    timeout=10
                )
                return {
                    "success": False,
                    "message": (
                        f"⏱️ **Timeout:** Login took longer than {timeout_seconds} seconds.\n\n"
                        "Please use this tool again and complete login faster.\n"
                        "Make sure to log in to pathofexile.com in the opened browser."
                    ),
                    "poesessid": None
                }
            
            # Step 3: Close browser
            await self._run_command(
                ["agent-browser", "--session", self.session_name, "close"],
                timeout=10
            )
            
            # Step 4: Save to .env
            self._save_poesessid(poesessid)
            
            return {
                "success": True,
                "message": (
                    f"✅ **SUCCESS!** Authentication complete.\n\n"
                    f"- POESESSID captured: {poesessid[:20]}...\n"
                    f"- Saved to: {self.env_file}\n\n"
                    "**Next Steps:**\n"
                    "1. Restart the MCP server for changes to take effect\n"
                    "2. Use `search_trade_items` tool to find gear upgrades\n\n"
                    "**Note:** The cookie will expire after some time. "
                    "Run this tool again to refresh when needed."
                ),
                "poesessid": poesessid
            }
            
        except Exception as e:
            logger.error(f"agent-browser auth failed: {e}", exc_info=True)
            # Try to close browser on error
            try:
                await self._run_command(
                    ["agent-browser", "--session", self.session_name, "close"],
                    timeout=10
                )
            except:
                pass
            
            return {
                "success": False,
                "message": f"❌ Authentication failed: {str(e)}",
                "poesessid": None
            }
    
    async def _run_command(self, cmd: list, timeout: int) -> dict:
        """Run a shell command asynchronously."""
        logger.debug(f"Running command: {' '.join(cmd)}")
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout
            )
            
            return {
                "returncode": process.returncode,
                "stdout": stdout.decode().strip() if stdout else "",
                "stderr": stderr.decode().strip() if stderr else ""
            }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "returncode": -1,
                "stdout": "",
                "stderr": f"Command timed out after {timeout}s"
            }
    
    async def _poll_for_cookie(self, timeout_seconds: int) -> Optional[str]:
        """
        Poll agent-browser cookies until POESESSID is found or timeout.
        
        Returns:
            POESESSID value or None if timeout
        """
        check_interval = 2  # Check every 2 seconds
        elapsed = 0
        
        while elapsed < timeout_seconds:
            # Get cookies
            result = await self._run_command(
                ["agent-browser", "--session", self.session_name, "cookies", "--json"],
                timeout=10
            )
            
            if result["returncode"] == 0 and result["stdout"]:
                try:
                    cookies = json.loads(result["stdout"])
                    
                    # Look for POESESSID
                    for cookie in cookies:
                        if cookie.get("name") == "POESESSID":
                            poesessid = cookie.get("value")
                            if poesessid:
                                logger.info(f"Found POESESSID: {poesessid[:20]}...")
                                return poesessid
                                
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse cookies JSON: {result['stdout'][:100]}")
            
            # Wait before next check
            await asyncio.sleep(check_interval)
            elapsed += check_interval
            
            # Log progress every 10 seconds
            if elapsed % 10 == 0:
                logger.info(f"Still waiting for login... ({elapsed}s elapsed)")
        
        return None
    
    def _save_poesessid(self, poesessid: str):
        """Save POESESSID to .env file."""
        env_lines = []
        poesessid_found = False
        
        if self.env_file.exists():
            with open(self.env_file, 'r', encoding='utf-8') as f:
                env_lines = f.readlines()
            
            # Update existing POESESSID
            for i, line in enumerate(env_lines):
                if line.strip().startswith('POESESSID='):
                    env_lines[i] = f'POESESSID={poesessid}\n'
                    poesessid_found = True
                    break
        
        # Add new POESESSID if not found
        if not poesessid_found:
            if env_lines and not env_lines[-1].endswith('\n'):
                env_lines.append('\n')
            
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            env_lines.append(f'\n# Path of Exile Trade Site Session Cookie (via agent-browser)\n')
            env_lines.append(f'# Obtained: {timestamp}\n')
            env_lines.append(f'POESESSID={poesessid}\n')
        
        # Write back
        with open(self.env_file, 'w', encoding='utf-8') as f:
            f.writelines(env_lines)
        
        logger.info(f"Saved POESESSID to {self.env_file}")


# Convenience function for MCP tool
async def setup_trade_auth_browser(session_name: str = "poe2-trade-auth", 
                                    timeout_seconds: int = 300) -> dict:
    """
    Set up trade authentication using agent-browser CLI.
    
    This is a convenience function that can be called from the MCP tool handler.
    """
    auth = AgentBrowserAuth(session_name=session_name)
    return await auth.setup_auth(timeout_seconds=timeout_seconds)
