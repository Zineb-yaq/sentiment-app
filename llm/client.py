"""Client du modèle de langage (TP7) : un serveur compatible OpenAI, ici Ollama."""
import time
from dataclasses import dataclass

import httpx

from rag import config


class LLMIndisponible(RuntimeError):
    """Le serveur ne répond pas, ou le modèle demandé n'est pas installé."""


@dataclass
class Reponse:
    texte: str
    latence_s: float
    tokens_entree: int
    tokens_sortie: int


class LLMClient:
    def __init__(self, base_url: str | None = None, modele: str | None = None,
                 http: httpx.Client | None = None) -> None:
        self.base_url = (base_url or config.llm_base_url()).rstrip("/")
        self.modele = modele or config.llm_model()
        # Le premier appel charge le modèle en mémoire : il peut être long.
        self.http = http or httpx.Client(timeout=300)

    def chat(self, system: str, user: str, json_mode: bool = False) -> Reponse:
        corps: dict = {
            "model": self.modele,
            "temperature": config.llm_temperature(),
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        if json_mode:
            corps["response_format"] = {"type": "json_object"}
        debut = time.perf_counter()
        try:
            r = self.http.post(f"{self.base_url}/chat/completions", json=corps)
            r.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise LLMIndisponible(f"le serveur refuse l'appel ({e.response.status_code}) : "
                                  f"{e.response.text[:200]}") from e
        except httpx.HTTPError as e:
            raise LLMIndisponible(f"aucune réponse de {self.base_url} : Ollama est-il démarré ?") from e
        donnees = r.json()
        usage = donnees.get("usage") or {}
        return Reponse(donnees["choices"][0]["message"]["content"] or "", time.perf_counter() - debut,
                       usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0))
