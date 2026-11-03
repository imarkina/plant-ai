from datetime import datetime
from typing import Callable
from zoneinfo import ZoneInfo

from app.config import GEMINI_MODEL, client, MAX_AGENT_LOOP_STEPS
from google.genai import types


async def run_agent(question: str, gemini_tools: list, call_tool: Callable,
                    contents: list):
    today = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%d.%m.%Y")
    config = types.GenerateContentConfig(
        tools=gemini_tools,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        system_instruction=(f"Сегодня {today} "
                            "Если для инструмента не хватает данных (например, города), не придумывай их, а спроси пользователя. Советы по уходу бери только из match_care_knowledge. Если инструмент вернул ошибку или ничего не нашёл — прямо скажи, что не удалось проверить по базе знаний. Общий совет давай только с пометкой, что он не из проверенной базы"),
    )
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=question)]))

    for step in range(MAX_AGENT_LOOP_STEPS):
        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL, contents=contents, config=config,
        )

        if not response.function_calls:
            contents.append(response.candidates[0].content)
            yield {"type": "TEXT_DELTA", "text": response.text}
            yield {"type": "DONE"}
            return

        contents.append(response.candidates[0].content)

        parts = []

        for call in response.function_calls:
            yield {"type": "TOOL_START", "tool": call.name}
            try:
                result = await call_tool(call.name, call.args)
                yield {"type": "TOOL_END", "tool": call.name, "ok": True}
                parts.append(types.Part.from_function_response(
                    name=call.name, response={"result": result},
                ))
            except Exception as e:
                yield {"type": "TOOL_END", "tool": call.name, "ok": False}
                parts.append(types.Part.from_function_response(
                    name=call.name, response={"error": str(e)},
                ))
                print(e)

        contents.append(types.Content(role="user", parts=parts))

    yield {"type": "ERROR", "text": "Агент не смог ответить за отведённое число шагов"}
