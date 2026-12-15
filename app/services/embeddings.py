import httpx
from app.config import APP_URL, GEMINI_PROXY_SECRET


async def embed_text(text: str) -> list[float]:
    """Превращает текст в вектор через /api/embed plant-app — той же моделью, что и база.

    /api/embed пускает только вошедших пользователей и свои серверы по X-Proxy-Secret.
    """
    async with httpx.AsyncClient(timeout=30) as http:
        resp = await http.post(
            f"{APP_URL}/api/embed",
            json={"text": text},
            headers={"X-Proxy-Secret": GEMINI_PROXY_SECRET or ""},
        )
        resp.raise_for_status()
        return resp.json()["embedding"]
