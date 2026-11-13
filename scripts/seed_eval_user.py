import asyncio
import uuid

from app.config import EVAL_USER_ID, TEST_USER_ID
from app.services.supabase import get_supabase

# любой фиксированный UUID: из него и старого id детерминированно получается новый
NAMESPACE = uuid.UUID("5e3d7c10-8a4b-4f2e-9c61-2b7d0f4a9e11")

CHILD_TABLES = ["care_tasks", "plant_care_logs", "photos"]


def eval_id(source_id: str) -> str:
    """Один и тот же исходный id всегда даёт один и тот же новый id."""
    return str(uuid.uuid5(NAMESPACE, str(source_id)))


async def main():
    # защита: без неё скрипт удалил бы твои настоящие данные
    if not EVAL_USER_ID or EVAL_USER_ID == TEST_USER_ID:
        raise SystemExit("EVAL_USER_ID не задан или совпадает с TEST_USER_ID — стоп")

    db = await get_supabase()

    # 1. чистим всё у тестового пользователя: сначала дочерние таблицы, потом растения
    for table in [*CHILD_TABLES, "plants"]:
        await db.table(table).delete().eq("user_id", EVAL_USER_ID).execute()

    # 2. копируем растения
    plants = (await db.table("plants").select("*").eq("user_id", TEST_USER_ID).execute()).data
    for p in plants:
        p["id"] = eval_id(p["id"])
        p["user_id"] = EVAL_USER_ID
    if plants:
        await db.table("plants").insert(plants).execute()
    print(f"plants: {len(plants)}")

    # 3. копируем задачи, логи полива и фото с анализами и эмбеддингами
    for table in CHILD_TABLES:
        rows = (await db.table(table).select("*").eq("user_id", TEST_USER_ID).execute()).data
        for r in rows:
            if "id" in r:
                r["id"] = eval_id(r["id"])
            r["user_id"] = EVAL_USER_ID
            r["plant_id"] = eval_id(r["plant_id"])
        if rows:
            await db.table(table).insert(rows).execute()
        print(f"{table}: {len(rows)}")

    # 4. новые id растений — их вставишь в кейсы
    print("\nid растений тестового пользователя:")
    for p in plants:
        print(f"  {p['name']}: {p['id']}")


if __name__ == "__main__":
    asyncio.run(main())