import asyncio

from app.agent.loop import run_agent
from app.agent.tools import make_tools
from app.config import TEST_USER_ID


async def chat():
    tools = make_tools(TEST_USER_ID)

    gemini_tools = list(tools.values())

    async def call_tool(name: str, args: dict):
        if name not in tools:
            raise KeyError(f"Инструмента {name} нет. Доступны: {', '.join(tools)}")
        return await tools[name](**args)

    contents = []
    while True:
        question = input("> ")
        if not question.strip():
            break
        async for event in run_agent(question, gemini_tools, call_tool, contents):
            print(event)


if __name__ == "__main__":
    asyncio.run(chat())