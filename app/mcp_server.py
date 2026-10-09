from mcp.server.mcpserver import MCPServer

from app.agent.tools import make_tools
from app.config import TEST_USER_ID

mcp = MCPServer("plant")


@mcp.tool()
async def ping() -> str:
    """Проверка связи с сервером plant."""
    return "pong"


tools = make_tools(TEST_USER_ID)

for tool in tools.values():
    mcp.tool()(tool)

if __name__ == "__main__":
    mcp.run(transport="stdio")
