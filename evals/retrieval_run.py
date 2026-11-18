import asyncio
import sys

from app.config import KNOWLEDGE_MATCH_COUNT, KNOWLEDGE_MATCH_THRESHOLD
from app.services.embeddings import embed_text
from app.services.supabase import get_supabase
from evals.retrieval_cases import RETRIEVAL_CASES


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


async def main(threshold: float = KNOWLEDGE_MATCH_THRESHOLD):
    recalls = []
    for case in RETRIEVAL_CASES:
        found = await search(case["question"], case["species"], threshold)
        found_topics = [r["topic"] for r in found]

        hits = sum(1 for t in case["expected_topics"] if t in found_topics)
        recall = hits / len(case["expected_topics"])

        recalls.append(recall)
        print(f"{case['id']}: recall={recall:.2f}")
        for r in found:
            print(f"    {r['topic']:<12} {r['similarity']:.3f}")

    print(f"\nthreshold={threshold}  mean recall@{KNOWLEDGE_MATCH_COUNT} = {(sum(recalls) / len(recalls)):.2f}")


if __name__ == "__main__":
    threshold = float(sys.argv[1]) if len(sys.argv) > 1 else KNOWLEDGE_MATCH_THRESHOLD
    asyncio.run(main(threshold))