"""Réglages du RAG, lus dans .env. Une variable déjà définie dans la session l'emporte."""
import os
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "data" / "corpus"
load_dotenv(RACINE / ".env", override=False)


def llm_base_url() -> str:
    return os.environ.get("LLM_BASE_URL") or "http://localhost:11434/v1"


def llm_model() -> str:
    return os.environ.get("LLM_MODEL") or "qwen2.5:3b"


def llm_temperature() -> float:
    return float(os.environ.get("LLM_TEMPERATURE") or 0)


def emb_model() -> str:
    return os.environ.get("EMB_MODEL") or "ibm-granite/granite-embedding-107m-multilingual"


def chroma_dir() -> Path:
    return RACINE / (os.environ.get("CHROMA_DIR") or "data/chroma")


def seuil() -> float:
    return float(os.environ.get("RAG_SEUIL") or 0.65)


def nettoyer_actif() -> bool:
    return os.environ.get("RAG_NETTOYER", "1") != "0"
