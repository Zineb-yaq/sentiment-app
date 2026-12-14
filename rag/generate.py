"""Pipeline complet : recherche, seuil, modèle, vérification des citations."""
import re

from llm.client import LLMClient
from rag import config
from rag.prompts import ABSTENTION, SYSTEME, construire_prompt
from rag.retrieve import rechercher
from rag.schemas import Citation, CitationVerifiee, RagAnswer, RagResponse, Source
from rag.structured import Chat, SortieInvalide, generer_json

EXTRAIT_MIN = 8  # en dessous, un extrait comme « le » se trouverait dans n'importe quel passage


def _normaliser(texte: str) -> str:
    """Ignore la casse, les espaces, le balisage Markdown et la forme des apostrophes."""
    texte = texte.replace("\\n", " ")  # le modèle écrit parfois les deux caractères \ et n
    return re.sub(r"\s+", " ", re.sub(r"[`*|]", " ", texte.replace("’", "'"))).strip(" .…\"'").lower()


def verifier_citations(citations: list[Citation], passages: list[Source]
                       ) -> tuple[list[CitationVerifiee], list[Citation]]:
    """Garde une citation si l'extrait figure mot pour mot dans un des passages retrouvés.

    Le modèle recopie souvent bien mais se trompe de numéro : le texte fait foi, le code corrige le numéro.
    """
    textes = [_normaliser(p.texte) for p in passages]
    valides, rejetees = [], []
    for c in citations:
        extrait = _normaliser(c.extrait)
        numeros = [n for n, texte in enumerate(textes, start=1) if extrait in texte]
        if len(extrait) < EXTRAIT_MIN or not numeros:
            rejetees.append(c)
            continue
        numero = c.passage if c.passage in numeros else numeros[0]
        valides.append(CitationVerifiee(passage=numero, extrait=c.extrait, source=passages[numero - 1].source))
    return valides, rejetees


def repondre(question: str, k: int = 4, tp: str | None = None, client: Chat | None = None) -> RagResponse:
    passages = rechercher(question, k, tp)

    # Barrière 1 : rien d'assez proche, inutile d'appeler le modèle.
    if not passages or passages[0].score < config.seuil():
        return RagResponse(reponse=ABSTENTION, hors_corpus=True, llm_appele=False, sources=passages)

    # Barrière 2 : la consigne demande de s'abstenir si les passages ne suffisent pas.
    try:
        brut = generer_json(client or LLMClient(), SYSTEME, construire_prompt(question, passages), RagAnswer)
    except SortieInvalide:
        return RagResponse(reponse=ABSTENTION, hors_corpus=True, llm_appele=True, sources=passages)

    # Barrière 3 : le code vérifie. Aucune citation valide, aucune réponse.
    valides, rejetees = verifier_citations(brut.citations, passages)
    if brut.hors_corpus or not valides:
        return RagResponse(reponse=ABSTENTION, hors_corpus=True, llm_appele=True,
                           citations_rejetees=rejetees, sources=passages)
    return RagResponse(reponse=brut.reponse, citations=valides, hors_corpus=False, llm_appele=True,
                       citations_rejetees=rejetees, sources=passages)
