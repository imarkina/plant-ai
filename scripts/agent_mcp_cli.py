import asyncio
import sys

from mcp import Client, StdioServerParameters

from app.agent.loop import run_agent
from app.agent.mcp_adapter import mcp_tools_to_gemini

server = StdioServerParameters(
    command=sys.executable,
    args=["-m", "app.mcp_server"],
)


async def main():
    async with Client(server) as mcp_client:
        result = await mcp_client.list_tools()
        gemini_tools = mcp_tools_to_gemini(result.tools)

        async def call_tool(name: str, args: dict):
            res = await mcp_client.call_tool(name, args)
            if res.is_error:
                raise RuntimeError(res.content[0].text)
            return res.structured_content

        contents = []
        print("Чат с агентом 持plant через MCP. Пустая строка — выход.")
        while True:
            question = input("> ")
            if not question.strip():
                break
            answer = await run_agent(question, [gemini_tools], call_tool, contents)
            print(answer)


if __name__ == "__main__":
    asyncio.run(main())