"""Corpus -> index.

Usage : python -m rag.ingest [--vider]
"""
import argparse
import re
from pathlib import Path

from rag import config, index
from rag.chunking import decouper, nettoyer


def tp_du_fichier(nom: str) -> str:
    """« TP6_docker_enonce.md » -> « TP6 »."""
    m = re.match(r"TP\d+", nom)
    return m.group(0) if m else "AUTRE"


def ingerer(dossier: Path | None = None, vider: bool = False) -> dict[str, int]:
    """Indexe les .md du dossier. Renvoie le nombre de chunks par fichier."""
    collection = index.collection()
    if vider and collection.count():
        collection.delete(ids=collection.get(include=[])["ids"])
    bilan = {}
    for fichier in sorted((dossier or config.CORPUS).glob("*.md")):
        texte = fichier.read_text(encoding="utf-8")
        if config.nettoyer_actif():
            texte = nettoyer(texte)
        chunks = decouper(texte)
        # Un fichier raccourci laisserait ses anciens chunks : on les retire d'abord.
        collection.delete(where={"source": fichier.name})
        bilan[fichier.name] = len(chunks)
        if not chunks:
            continue
        collection.add(
            ids=[f"{fichier.name}#{i}" for i in range(len(chunks))],
            documents=[c.texte for c in chunks],
            embeddings=index.encoder([f"{c.titre}\n{c.texte}" for c in chunks]),
            metadatas=[{"source": fichier.name, "tp": tp_du_fichier(fichier.name), "titre": c.titre}
                       for c in chunks],
        )
    return bilan


def main() -> int:
    parser = argparse.ArgumentParser(description="Indexe data/corpus dans ChromaDB")
    parser.add_argument("--vider", action="store_true", help="efface l'index avant")
    args = parser.parse_args()
    bilan = ingerer(vider=args.vider)
    for nom, n in bilan.items():
        print(f"{n:4d} chunks  {nom}")
    print(f"{sum(bilan.values())} chunks indexés, {index.collection().count()} dans l'index")
    return 0 if bilan else 1


if __name__ == "__main__":
    raise SystemExit(main())
