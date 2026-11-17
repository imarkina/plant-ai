import re
import sys
from collections import Counter
from typing import Literal

from app.agent.loop import run_agent
from app.agent.tools import make_tools
from app.config import EVAL_USER_ID
import asyncio
from evals.cases import CASES
from evals.judge import judge
from datetime import datetime, timezone


def make_recording_call_tool(tools: dict):
    calls = []

    async def call_tool(name: str, args: dict):
        record = {"name": name, "args": args, "result": None}
        calls.append(record)
        if name not in tools:
            raise KeyError(f"Инструмента {name} нет. Доступны: {', '.join(tools)}")

        result = await tools[name](**args)

        record["result"] = result

        return result

    return call_tool, calls


async def mark_task_done_fake(
        plant_id: str,
        care_type: Literal["watering", "misting", "feeding"],
) -> dict:
    now = datetime.now(timezone.utc).isoformat()

    return {"plant_id": plant_id, "care_type": care_type, "done_at": now}


async def run_case(question: str) -> dict:
    tools = make_tools(EVAL_USER_ID)

    gemini_tools = list(tools.values())

    call_tool, calls = make_recording_call_tool({**tools, "mark_task_done": mark_task_done_fake})

    tokens_in = 0
    tokens_out = 0
    contents = []
    answer = []
    error = None

    try:
        async for event in run_agent(question, gemini_tools, call_tool, contents):
            if event["type"] == "TEXT_DELTA":
                answer.append(event["text"])
            elif event["type"] == "USAGE":
                tokens_in += event["input"]
                tokens_out += event["output"]
            elif event["type"] == "ERROR":
                error = event["text"]
    except Exception as e:
        error = str(e)

    return {
        "answer": "".join(answer),
        "calls": calls,
        "error": error,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out
    }


def check_case(case: dict, result: dict) -> list[str]:
    problems = []
    called = [c["name"] for c in result["calls"]]

    # 1. ошибка агента или исключение → сразу нарушение
    if result.get("error"):
        problems.append(f"ошибка агента: {result['error']}")
        return problems
    # 2. каждый инструмент из required_tools должен быть в called

    for tool in case.get("required_tools", []):
        if tool not in called:
            problems.append(f"не вызван инструмент: {tool}")

    # 3. всё, что вызвано, но нет ни в required_tools, ни в allowed_tools, → запрещённый вызов

    permitted = case.get("required_tools", []) + case.get("allowed_tools", [])
    for name in called:
        if name not in permitted:
            problems.append(f"вызван запрещённый инструмент: {name}")

    # 4. tool_counts: сколько раз вызван инструмент == ожидаемое
    counts = Counter(called)
    for name, expected in case.get("tool_counts", {}).items():
        if counts[name] != expected:
            problems.append(f"{name}: вызван {counts[name]} раз, ожидалось {expected}")

    # 5. required_args: есть ли вызов с таким именем, у которого ВСЕ перечисленные аргументы совпадают

    for req in case.get("required_args", []):
        ok = any(
            call["name"] == req["name"]
            and all(call["args"].get(k) == v for k, v in req["args"].items())
            for call in result["calls"]
        )
        if not ok:
            problems.append(f"нет вызова {req['name']} с аргументами {req['args']}")
    # 6. must_contain: каждая строка есть в ответе
    for text in case.get("must_contain", []):
        if text not in result["answer"]:
            problems.append(f"в ответе нет: {text}")

    # 7. must_not_match: ни одна регулярка не находится в ответе
    for pattern in case.get("must_not_match", []):
        if re.search(pattern, result["answer"]):
            problems.append(f"в ответе найдено запрещённое по шаблону: {pattern}")

    return problems


RUNS = 3  # сколько раз гоняем каждый кейс
PAUSE = 30  # секунд между прогонами, чтобы не упереться в лимит 5 запросов в минуту


async def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for case in CASES:
        passed = 0
        errors = 0
        tokens_in = 0
        tokens_out = 0
        if only and case["id"] != only:
            continue
        for i in range(RUNS):
            result = await run_case(case["question"])
            if result["error"]:
                errors += 1
                print(f"[{case['id']} #{i + 1}] ERROR: {result['error'][:150]}")
            else:
                problems = check_case(case, result)

                problems += await judge(case, result)

                if problems:
                    print(f"[{case['id']} #{i + 1}] FAIL")
                    for p in problems:
                        print(f"    - {p}")
                    print(f"    calls: {[c['name'] for c in result['calls']]}")
                    print(f"    answer: {result['answer'][:300]}")
                else:
                    passed += 1
                    tokens_in += result["tokens_in"]
                    tokens_out += result["tokens_out"]

            await asyncio.sleep(PAUSE)
        valid = RUNS - errors

        avg = f", ~{tokens_in // passed} in / {tokens_out // passed} out" if passed else ""
        print(f"{case['id']}: {passed}/{valid}" + (f" ({errors} error)" if errors else "") + avg + "\n")


if __name__ == "__main__":
    asyncio.run(main())
