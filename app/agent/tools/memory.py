from app.config import DIAGNOSIS_HISTORY_LIMIT, KNOWLEDGE_MATCH_THRESHOLD, SYMPTOMS_SIMILARITY_MATCH_THRESHOLD
from app.services.embeddings import embed_text
from app.services.supabase import get_supabase
from app.utils import cosine_similarity


def make_memory_tools(user_id: str) -> dict:
    async def get_diagnosis_history(plant_id: str) -> list:
        """Хронология диагнозов: последний диагноз, как менялось здоровье во времени.
        Для поиска похожих симптомов используй search_similar_cases"""
        db = await get_supabase()
        res = await (
            db.table("photos")
            .select("created_at, status:analysis->health->>status, diagnosis:analysis->health->>diagnosis")
            .eq("user_id", user_id)
            .eq("plant_id", plant_id)
            .not_.is_("analysis", "null")
            .order("created_at", desc=True)
            .limit(DIAGNOSIS_HISTORY_LIMIT)
            .execute()
        )

        return res.data

    async def search_similar_cases(plant_id: str, symptoms: str) -> dict:
        """используй, когда пользователь описывает текущие симптомы и спрашивает, были ли такие раньше.
        Передай симптомы своими словами, например "коричневые сухие края листьев"""
        symptoms_embedding = await embed_text(symptoms)

        db = await get_supabase()
        res = await (
            db.table("photos")
            .select("created_at, status:analysis->health->>status, diagnosis:analysis->health->>diagnosis, embedding")
            .eq("user_id", user_id)
            .eq("plant_id", plant_id)
            .not_.is_("embedding", "null")
            .order("created_at", desc=True)
            .execute()
        )



        if len(res.data) == 0:
            return {
                "found": False,
                "message": "у растения нет фото с анализом"
            }

        similar_cases = []

        for row in res.data:

            similarity = cosine_similarity(symptoms_embedding, row["embedding"])

            if similarity > SYMPTOMS_SIMILARITY_MATCH_THRESHOLD:
                similar_cases.append({
                    "created_at": row["created_at"],
                    "status": row["status"],
                    "diagnosis": row["diagnosis"],
                    "similarity": similarity
                })

        if len(similar_cases) == 0:
            return {
                "found": False,
                "message": "похожих случаев нет"
            }

        result = sorted(similar_cases, key=lambda case: case.get("similarity"), reverse=True)[:3]

        return {
            "found": True,
            "result": result
        }

    return {
        "get_diagnosis_history": get_diagnosis_history,
        "search_similar_cases": search_similar_cases
    }
