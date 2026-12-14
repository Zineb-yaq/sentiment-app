"""Contrats du RAG (Pydantic) : ce que le modèle doit rendre, et ce que l'API renvoie."""
from pydantic import BaseModel, Field


class Citation(BaseModel):
    """Un extrait recopié d'un passage, désigné par son numéro dans le prompt."""

    passage: int = Field(..., description="Numéro du passage, à partir de 1")
    extrait: str = Field(..., description="Morceau de phrase recopié mot pour mot du passage")


class RagAnswer(BaseModel):
    """Sortie du modèle. Pydantic en contrôle la forme, pas la vérité."""

    reponse: str
    citations: list[Citation] = []
    hors_corpus: bool


class Source(BaseModel):
    """Un passage retrouvé."""

    id: str
    source: str
    tp: str
    titre: str
    score: float
    texte: str


class CitationVerifiee(Citation):
    source: str = Field(..., description="Fichier du corpus d'où vient le passage")


class RagResponse(BaseModel):
    """Réponse complète : le texte, ses preuves et ce que le code a retiré."""

    reponse: str
    citations: list[CitationVerifiee] = []
    hors_corpus: bool
    llm_appele: bool
    citations_rejetees: list[Citation] = []
    sources: list[Source] = []
