"""T2 : JSON validé par Pydantic, avec une relance après une erreur de schéma."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from typing import Literal

from pydantic import BaseModel, Field

from llm.client import LLMClient
from rag.structured import SortieInvalide, generer_json


class Avis(BaseModel):
    sentiment: Literal["POSITIVE", "NEGATIVE"]
    confiance: int = Field(..., ge=0, le=100)


class Espion(LLMClient):
    """Affiche chaque réponse brute, pour voir la relance."""

    def chat(self, system, user, json_mode=False):
        r = super().chat(system, user, json_mode)
        print("  brut :", " ".join(r.texte.split()))
        return r


AVIS = "Livraison rapide mais produit cassé, je suis déçu."
CONSIGNES = {
    "consigne complète": 'Classe l\'avis. JSON : {"sentiment": "POSITIVE" ou "NEGATIVE", "confiance": entier de 0 à 100}',
    "consigne vague (la relance doit corriger)": "Classe l'avis. Réponds en JSON avec sentiment et confiance.",
}
for nom, consigne in CONSIGNES.items():
    print(nom)
    try:
        print("  validé :", generer_json(Espion(), consigne, AVIS, Avis))
    except SortieInvalide as e:
        print("  refusé après relance :", str(e).splitlines()[0])
