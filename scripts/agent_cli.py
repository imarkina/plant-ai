from app.agent.loop import run_agent
import asyncio

from app.agent.tools import make_tools

async def chat():
    contents = []
    tools = make_tools("3758ff46-f092-415f-a440-f526c067383a")
    while True:
        question = input("> ")
        if not question.strip():
            break
        answer = await run_agent(question, tools, contents)   # ← передаём её внутрь
        print(answer)

if __name__ == "__main__":
    asyncio.run(chat())