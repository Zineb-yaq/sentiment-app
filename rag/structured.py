"""Obtenir du JSON valide : le schéma est contrôlé, et une erreur donne droit à une relance."""
from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from llm.client import Reponse


class Chat(Protocol):
    def chat(self, system: str, user: str, json_mode: bool = False) -> Reponse: ...


M = TypeVar("M", bound=BaseModel)


class SortieInvalide(ValueError):
    """Le modèle n'a pas rendu un JSON conforme, même après relance."""


def generer_json(client: Chat, system: str, user: str, schema: type[M], relances: int = 1) -> M:
    demande = user
    for essai in range(relances + 1):
        texte = client.chat(system, demande, json_mode=True).texte
        try:
            return schema.model_validate_json(texte)
        except ValidationError as e:
            if essai == relances:
                raise SortieInvalide(str(e)) from e
            erreurs = "; ".join(f"{'.'.join(map(str, x['loc'])) or 'JSON'} : {x['msg']}" for x in e.errors())
            demande = (f"{user}\n\nTa réponse précédente était invalide ({erreurs}). "
                       f"Réponse précédente : {texte[:500]}\nRenvoie uniquement le JSON corrigé.")
    raise AssertionError("inatteignable")
