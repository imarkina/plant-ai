from app.services.supabase import get_supabase


def make_plant_tools(user_id: str) -> dict:
    async def list_plants() -> list[dict]:
        """Возвращает список растений пользователя: id, имя и вид.
        Если пользователь называет растение, которого нет в списке ни по имени, ни по виду,
        скажи, что это растение не нашёл, и попроси уточнить только его;
        по остальным растениям отвечай как обычно. Не сопоставляй его наугад
        с другими растениями, особенно с теми, у которых вид не указан."""
        db = await get_supabase()
        res = await (
            db.table("plants")
            .select("id, name, custom_species_name, species(common_name)")
            .eq("user_id", user_id)
            .eq("is_archived", False)
            .execute()
        )
        rows = res.data
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "species": (row["species"] or {}).get("common_name") or row["custom_species_name"],
            }
            for row in rows
        ]

    return {
        "list_plants": list_plants,
    }
