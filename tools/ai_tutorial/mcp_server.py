# mcp_server.py - offer LabMate's read-only tools to any MCP app (Claude Desktop, VS Code and others)
from mcp.server.mcpserver import MCPServer              # mcp 2.x (version 1 called it FastMCP)

import tools

server = MCPServer("labmate")


@server.tool()
def count_failures(address: str) -> str:
    """Count failed sign-ins from one address in the user's lab (192.168.56.x)."""
    return tools.count_failures(address)


@server.tool()
def read_note(name: str) -> str:
    """Read one of the user's security notes by file name, for example ssh.md."""
    return tools.read_note(name)


if __name__ == "__main__":
    server.run(transport="stdio")      # stdio: the app starts this program and talks to it through a pipe; no network port is opened
