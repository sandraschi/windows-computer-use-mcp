"""PyWinAuto MCP - Windows UI automation via FastMCP."""

# Before the imports: app.py reads it while this package is still loading.
__version__ = "0.8.1"

from .main import app as mcp
from .main import main

__all__ = ["main", "mcp"]
