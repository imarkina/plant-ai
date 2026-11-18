import asyncio
import sys

from app.config import KNOWLEDGE_MATCH_COUNT, KNOWLEDGE_MATCH_THRESHOLD
from app.services.embeddings import embed_text
from app.services.supabase import get_supabase
from evals.retrieval_cases import RETRIEVAL_CASES


async def keyword_search(question: str, species: str, count: int) -> list[dict]:
    db = await get_supabase()
    res = await db.rpc("keyword_search_care_knowledge", {
        "query_text": question,
        "filter_species": species,
        "match_count": count,
    }).execute()
    return res.data

async def search(question: str, species: str, threshold: float) -> list[dict]:
    embedding = await embed_text(question)
    db = await get_supabase()
    res = await db.rpc("match_care_knowledge", {
        "query_embedding": embedding,
        "match_threshold": threshold,
        "match_count": KNOWLEDGE_MATCH_COUNT,
        "filter_species": species,
    }).execute()
    return res.data

def rrf(result_lists: list[list[dict]], k: int = 60) -> list[str]:
    scores = {}  # тема → сумма очков
    for results in result_lists:
        for place, r in enumerate(results, start=1):
            scores[r["topic"]] = scores.get(r["topic"], 0) + 1 / (k + place)
    return sorted(scores, key=scores.get, reverse=True)

def recall_of(expected: list[str], topics: list[str]) -> float:
    hits = sum(1 for t in expected if t in topics)
    return hits / len(expected)


async def main(threshold: float = KNOWLEDGE_MATCH_THRESHOLD):
    k = KNOWLEDGE_MATCH_COUNT
    totals = {"vector": [], "keyword": [], "hybrid": []}

    for case in RETRIEVAL_CASES:
        vec = await search(case["question"], case["species"], threshold)
        kw = await keyword_search(case["question"], case["species"], k)

        topics = {
            "vector": [r["topic"] for r in vec],
            "keyword": [r["topic"] for r in kw],
            "hybrid": rrf([vec, kw])[:k],
        }
        for name, found in topics.items():
            totals[name].append(recall_of(case["expected_topics"], found))

        print(f"{case['id']}:")
        for name, found in topics.items():
            print(f"    {name:<8} {totals[name][-1]:.2f}  {found}")

    print()
    for name, values in totals.items():
        print(f"{name:<8} mean recall@{k} = {sum(values) / len(values):.2f}")

if __name__ == "__main__":
    threshold = float(sys.argv[1]) if len(sys.argv) > 1 else KNOWLEDGE_MATCH_THRESHOLD
    asyncio.run(main(threshold))