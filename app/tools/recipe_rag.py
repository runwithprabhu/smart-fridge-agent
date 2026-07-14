"""
Recipe RAG tool.

Original: Recipe RAG pipeline over Samsung's recipe corpus.
Prototype: Chroma (ephemeral, in-memory) + sentence-transformers embeddings
over a small seed corpus. Swap the embedding model for "BAAI/bge-m3" and
point Chroma at a PersistentClient for a production-sized corpus.
"""
import json
from pathlib import Path
from functools import lru_cache

import chromadb
from sentence_transformers import SentenceTransformer

_DATA_PATH = Path(__file__).parent.parent / "data" / "mock_recipes.json"

# bge-small keeps the prototype lightweight; swap to "BAAI/bge-m3" for
# multilingual / higher-fidelity retrieval in production.
_EMBED_MODEL_NAME = "BAAI/bge-small-en-v1.5"


@lru_cache(maxsize=1)
def _embedder() -> SentenceTransformer:
    return SentenceTransformer(_EMBED_MODEL_NAME)


@lru_cache(maxsize=1)
def _recipes() -> list[dict]:
    return json.loads(_DATA_PATH.read_text())


@lru_cache(maxsize=1)
def _collection():
    client = chromadb.EphemeralClient(
        settings=chromadb.config.Settings(anonymized_telemetry=False)
    )
    collection = client.create_collection("recipes")

    recipes = _recipes()
    docs = [
        f"{r['name']}. Ingredients: {', '.join(r['ingredients'])}. "
        f"Total time: {r['total_time_minutes']} minutes."
        for r in recipes
    ]
    embeddings = _embedder().encode(docs).tolist()

    # Chroma metadata values must be scalar (str/int/float/bool) -- lists like
    # `ingredients` and `steps` aren't allowed here, so we only store scalars
    # and look the full recipe back up by id after querying.
    metadatas = [
        {"name": r["name"], "total_time_minutes": r["total_time_minutes"]}
        for r in recipes
    ]

    collection.add(
        ids=[str(i) for i in range(len(recipes))],
        documents=docs,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return collection


def search_recipes(query: str, top_k: int = 3) -> list[dict]:
    collection = _collection()
    recipes = _recipes()
    query_embedding = _embedder().encode([query]).tolist()
    results = collection.query(query_embeddings=query_embedding, n_results=top_k)

    candidates = []
    for doc_id, dist in zip(results["ids"][0], results["distances"][0]):
        full_recipe = recipes[int(doc_id)]
        candidates.append({**full_recipe, "relevance_score": round(1 - dist, 3)})
    return candidates
