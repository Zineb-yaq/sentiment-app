"""Modèle d'embedding et collection ChromaDB. Chargés une fois par processus, au premier besoin."""
from functools import lru_cache
from typing import Any

from rag import config  # avant sentence_transformers : HF_HUB_OFFLINE est lu à son import

COLLECTION = "corpus_tp"


@lru_cache(maxsize=1)
def modele() -> Any:
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(config.emb_model())


def encoder(textes: list[str]) -> list[list[float]]:
    """Vecteurs de norme 1 : leur produit scalaire est la similarité cosinus."""
    return modele().encode(textes, normalize_embeddings=True, show_progress_bar=False).tolist()


@lru_cache(maxsize=1)
def collection() -> Any:
    import chromadb
    from chromadb.config import Settings

    client = chromadb.PersistentClient(path=str(config.chroma_dir()),
                                       settings=Settings(anonymized_telemetry=False))
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
