import asyncio
import json
import logging

from fastapi import FastAPI, UploadFile, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from langfuse import get_client, propagate_attributes
from pydantic import BaseModel
from starlette.responses import StreamingResponse

from app.agent.history import load_history, save_history
from app.agent.loop import run_agent
from app.agent.tools import make_tools
from app.config import MAX_FILE_SIZE, SUPPORTED_CONTENT_TYPES, ALLOWED_ORIGINS
from app.services.gemini import analyze_photo_image, GeminiQuotaError, GeminiConfigError, GeminiUnavailableError, \
    GeminiTimeoutError
from app.services.supabase import get_supabase
from app.utils import is_valid_image

logging.basicConfig(level=logging.INFO)

langfuse = get_client()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["POST"],
    allow_headers=["Content-Type", "Authorization"],
)


async def get_current_user_id(authorization: str | None = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = authorization.split("Bearer ")[1]

    db = await get_supabase()
    try:
        res = await db.auth.get_user(token)

        if not res.user or not res.user.id:
            raise HTTPException(status_code=401, detail="Not authenticated")
        return res.user.id
    except Exception as e:
        raise HTTPException(status_code=401, detail="Not authenticated")


# Фронт этим эндпоинтом не пользуется (анализ идёт через /api/analyze в plant-app),
# но пока он есть, он тратит квоту Gemini — поэтому только для вошедших.
@app.post("/analyze")
async def create_upload_file(file: UploadFile, user_id: str = Depends(get_current_user_id)):
    if (file.content_type or "").lower() not in SUPPORTED_CONTENT_TYPES:
        raise HTTPException(status_code=415, detail="File type not supported")
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large")
    if file.size == 0:
        raise HTTPException(status_code=400, detail="No image")

    file_image_bytes = await file.read()

    if not is_valid_image(file_image_bytes):
        raise HTTPException(status_code=422, detail="Invalid image")

    try:
        return await analyze_photo_image(file_image_bytes, file.content_type)
    except GeminiQuotaError as e:
        raise HTTPException(
            status_code=503,
            detail="Сервис перегружен, попробуйте позже",
            headers={"Retry-After": "60"}
        ) from e
    except GeminiConfigError as e:
        raise HTTPException(
            status_code=500,
            detail="Внутренняя ошибка сервиса",
        ) from e
    except GeminiUnavailableError as e:
        raise HTTPException(
            status_code=502,
            detail="Сервис недоступен, попробуйте позже",
        ) from e
    except GeminiTimeoutError as e:
        raise HTTPException(
            status_code=504,
            detail="Превышено время ожидания",
        ) from e


def format_sse(event: dict) -> str:
    return f"event: {event['type']}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"


class ChatRequest(BaseModel):
    chat_id: str
    message: str


@app.post("/chat")
async def chat(req: ChatRequest, user_id: str = Depends(get_current_user_id)):
    tools = make_tools(user_id)

    gemini_tools = list(tools.values())

    question = req.message

    async def call_tool(name: str, args: dict):
        if name not in tools:
            raise KeyError(f"Инструмента {name} нет. Доступны: {', '.join(tools)}")
        return await tools[name](**args)

    async def event_stream():
        contents = load_history(user_id, req.chat_id)
        contents_len = len(contents)
        with langfuse.start_as_current_observation(as_type="span", name="chat", input=req.message) as root:
            with propagate_attributes(user_id=user_id, session_id=req.chat_id):
                try:
                    async for event in run_agent(question, gemini_tools, call_tool, contents):
                        if event["type"] == "USAGE":
                            logging.info("tokens: in=%s out=%s thoughts=%s", event["input"], event["output"],
                                         event["thoughts"])
                            continue
                        yield format_sse(event)
                    save_history(user_id, req.chat_id, contents)

                except asyncio.CancelledError:
                    save_history(user_id, req.chat_id, contents[:contents_len])
                    raise
                except Exception:
                    save_history(user_id, req.chat_id, contents[:contents_len])
                    logging.exception("chat failed")
                    root.update(level="ERROR", status_message="chat failed")
                    yield format_sse({"type": "ERROR", "text": "Не получилось ответить, попробуйте ещё раз"})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
