from typing import Literal

import httpx

from app.config import APP_URL, KNOWLEDGE_MATCH_COUNT, KNOWLEDGE_MATCH_THRESHOLD
from app.services.embeddings import embed_text
from app.services.supabase import get_supabase


def make_match_care_knowledge_tools() -> dict:
    async def match_care_knowledge(question: str, species: Literal[
        "Калатея",
        "Монстера",
        "Пеперомия",
        "Пилея пеперомиевидная",
        "Фикус каучуковый",
        "Филодендрон розовая принцесса",
        "Хойя карноза",
        "Церопегия Вуди",
    ]) -> dict:
        """Ищет в базе знаний проверенные советы по уходу за видом растения:
        полив, свет, влажность, подкормка, температура, грунт, болезни и показывает источник.
        Используй, когда пользователь спрашивает, КАК ухаживать за растением.
        Не для истории ухода за растениями пользователя — для этого get_watering_history."""
        embedding = await embed_text(question)

        db = await get_supabase()
        res = await db.rpc("match_care_knowledge", {
            "query_embedding": embedding,
            "match_threshold": KNOWLEDGE_MATCH_THRESHOLD,
            "match_count": KNOWLEDGE_MATCH_COUNT,
            "filter_species": species,
        }).execute()

        chunks = res.data

        if len(chunks) == 0:
            return {
                "found": False,
                "message": "В базе знаний нет проверенных советов по этому вопросу.",
            }

        return {
            "found": True,
            "results": [
                {
                    "content": chunk["content"],
                    "source_url": chunk["source_url"],
                }
                for chunk in chunks
            ],
        }

    async def get_care_guide(species: Literal[
        "Калатея",
        "Монстера",
        "Пеперомия",
        "Пилея пеперомиевидная",
        "Фикус каучуковый",
        "Филодендрон розовая принцесса",
        "Хойя карноза",
        "Церопегия Вуди",
    ]) -> dict:
        """Ищет в базе знаний проверенные советы по уходу за видом растения:
                полив, свет, влажность, подкормка, температура, грунт, болезни и показывает источник.
                Используй, когда пользователь задает ОБЩИЙ вопрос, КАК ухаживать за абстрактным растением.
                Не для истории ухода за растениями пользователя — для этого get_watering_history."""

        db = await get_supabase()
        res = await (db.table("care_knowledge")
                     .select("topic", "species", "source_url", "content")
                     .eq("species", species)
                     .order("topic").execute())

        chunks = res.data

        if len(chunks) == 0:
            return {
                "found": False,
                "message": "В базе знаний нет проверенных советов по уходу за видом растения",
            }

        return {
            "found": True,
            "results": [
                {
                    "topic": chunk["topic"],
                    "species": chunk["species"],
                    "source_url": chunk["source_url"],
                    "content": chunk["content"]
                }
                for chunk in chunks
            ],
        }

    return {
        "match_care_knowledge": match_care_knowledge,
        "get_care_guide": get_care_guide
    }
