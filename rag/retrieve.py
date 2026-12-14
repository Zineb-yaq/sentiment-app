"""Question -> passages les plus proches, avec leur score (similarité cosinus)."""
from rag import index
from rag.schemas import Source


def rechercher(question: str, k: int = 4, tp: str | None = None) -> list[Source]:
    collection = index.collection()
    total = collection.count()
    if not total:
        return []
    r = collection.query(
        query_embeddings=index.encoder([question]),
        n_results=min(k, total),
        where={"tp": tp} if tp else None,
        include=["documents", "metadatas", "distances"],
    )
    return [
        Source(id=i, source=m["source"], tp=m["tp"], titre=m["titre"], score=round(1 - d, 4), texte=t)
        for i, t, m, d in zip(r["ids"][0], r["documents"][0], r["metadatas"][0], r["distances"][0],
                              strict=True)
    ]
