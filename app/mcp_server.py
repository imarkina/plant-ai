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

@mcp.resource("plant://garden", mime_type="application/json")
async def garden() -> list[dict]:
    """Сводка сада: все растения пользователя с именами и видами."""
    return await tools["list_plants"]()

@mcp.prompt(title="Утренний обход сада")
def morning_round() -> str:
    """План ухода на сегодня с учётом задач и погоды."""
    return (
        "Посмотри мои задачи по уходу на сегодня. "
        "Если для погоды не хватает города, спроси меня. "
        "Составь короткий план: что сделать в первую очередь, а что можно отложить."
    )

if __name__ == "__main__":
    mcp.run(transport="stdio")
