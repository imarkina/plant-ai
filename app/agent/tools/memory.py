from app.config import DIAGNOSIS_HISTORY_LIMIT
from app.services.supabase import get_supabase


def make_memory_tools(user_id: str) -> dict:
    async def get_diagnosis_history(plant_id: str) -> list:
        """Возращает последние диагнозы растения, от новых к старым.
        Используй, когда пользователь спрашивает, что было с растением в последнее время,
        как менялось его здоровье, какой был последний диагноз"""
        db = await get_supabase()
        res = await (
            db.table("photos")
            .select("created_at, status:analysis->health->>status, diagnosis:analysis->health->>diagnosis")
            .eq("user_id", user_id)
            .eq("plant_id", plant_id)
            .not_.is_("analysis", "null")
            .order("created_at", desc=False)
            .limit(DIAGNOSIS_HISTORY_LIMIT)
            .execute()
        )

        return res.data

    return {
        "get_diagnosis_history": get_diagnosis_history
    }
