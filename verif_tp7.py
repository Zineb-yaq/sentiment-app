"""T0 : le poste est-il prêt pour le TP7 ? Sept vérifications. Usage : python verif_tp7.py"""
import importlib.util
import shutil
import sys

import httpx

from rag import config


def modele_present() -> bool:
    r = httpx.get(f"{config.llm_base_url()}/models", timeout=5)
    return config.llm_model() in [m["id"] for m in r.json()["data"]]


def embedding_ok() -> bool:
    from rag.index import encoder

    return len(encoder(["essai"])[0]) == 384


VERIFICATIONS = [
    ("Python 3.11 ou plus", lambda: sys.version_info >= (3, 11)),
    ("paquets chromadb, sentence_transformers et dotenv",
     lambda: all(importlib.util.find_spec(m) for m in ("chromadb", "sentence_transformers", "dotenv"))),
    ("fichier .env", lambda: (config.RACINE / ".env").exists()),
    ("corpus dans data/corpus", lambda: any(config.CORPUS.glob("*.md"))),
    ("au moins 2 Go libres", lambda: shutil.disk_usage(config.RACINE).free > 2e9),
    (f"Ollama répond et {config.llm_model()} est installé", modele_present),
    ("modèle d'embedding en 384 dimensions", embedding_ok),
]

reussies = 0
for nom, verifier in VERIFICATIONS:
    try:
        ok, detail = bool(verifier()), ""
    except Exception as e:  # une vérification en panne ne doit pas masquer les suivantes
        ok, detail = False, f" ({type(e).__name__} : {e})"
    reussies += ok
    print(f"[{'OK' if ok else 'ECHEC'}] {nom}{detail}")
print(f"{reussies} sur {len(VERIFICATIONS)}")
raise SystemExit(0 if reussies == len(VERIFICATIONS) else 1)
