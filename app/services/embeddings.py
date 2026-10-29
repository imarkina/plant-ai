import httpx
from app.config import APP_URL


async def embed_text(text: str) -> list[float]:
    """Превращает текст в вектор через /api/embed 持plant — той же моделью, что и база."""
    async with httpx.AsyncClient(timeout=30) as http:
        resp = await http.post(f"{APP_URL}/api/embed", json={"text": text})
        resp.raise_for_status()
        return resp.json()["embedding"]
