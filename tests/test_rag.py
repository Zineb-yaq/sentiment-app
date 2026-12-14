"""Tests du RAG (TP7). Ni Ollama ni modèle d'embedding : les deux sont remplacés par des faux."""
import json

import pytest

pytest.importorskip("chromadb")
import httpx
from fastapi.testclient import TestClient

from api import rag_router
from api.rag_main import app
from llm.client import LLMClient, LLMIndisponible, Reponse
from rag import config, generate, index, ingest
from rag.chunking import decouper, nettoyer
from rag.eval import lire_questions
from rag.schemas import Citation, RagAnswer, Source
from rag.structured import SortieInvalide, generer_json

PASSAGE = Source(id="TP7_a.md#0", source="TP7_a.md", tp="TP7", titre="API", score=0.9,
                 texte="L'API se lance avec `uvicorn api.rag_main:app --port 8000`.")
BONNE = {"reponse": "Avec uvicorn.", "hors_corpus": False,
         "citations": [{"passage": 1, "extrait": "L'API se lance avec uvicorn"}]}


class FauxLLM:
    """Rend les réponses prévues, dans l'ordre, et garde les demandes reçues."""

    def __init__(self, *textes):
        self.textes = [t if isinstance(t, str) else json.dumps(t) for t in textes]
        self.demandes = []

    def chat(self, system, user, json_mode=False):
        self.demandes.append(user)
        return Reponse(self.textes.pop(0), 0.0, 0, 0)


@pytest.fixture
def passages(monkeypatch):
    """Fixe le résultat de la recherche et le seuil."""
    monkeypatch.setenv("RAG_SEUIL", "0.6")
    trouves = [PASSAGE]
    monkeypatch.setattr(generate, "rechercher", lambda q, k, tp: trouves)
    return trouves


@pytest.fixture
def index_temporaire(tmp_path, monkeypatch):
    """Une vraie base ChromaDB dans tmp_path, avec des vecteurs qui comptent quelques mots."""
    def encoder(textes):
        mots = ("docker", "uvicorn", "modèle")
        return [[1.0 + 9 * t.lower().count(m) for m in mots] for t in textes]

    monkeypatch.setenv("CHROMA_DIR", str(tmp_path / "chroma"))
    monkeypatch.setattr(index, "encoder", encoder)
    index.collection.cache_clear()
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "TP6_a.md").write_text("# Docker\n\nConstruire avec docker build.\n", encoding="utf-8")
    (corpus / "TP7_b.md").write_text("# API\n\nLancer uvicorn.\n<!-- uvicorn port 6666 -->\n",
                                     encoding="utf-8")
    monkeypatch.setattr(config, "CORPUS", corpus)
    yield corpus
    index.collection.cache_clear()


def test_decoupage_suit_les_titres():
    chunks = decouper("# A\n\ntexte a\n\n## B\n\ntexte b\n\n# C\n\ntexte c\n")
    assert [(c.titre, c.texte) for c in chunks] == [("A", "texte a"), ("A > B", "texte b"), ("C", "texte c")]


def test_diese_dans_un_bloc_de_code_n_est_pas_un_titre():
    chunks = decouper("# A\n\n```bash\n# commentaire\nls\n```\n")
    assert len(chunks) == 1 and "# commentaire" in chunks[0].texte


def test_decoupage_limite_les_mots_sans_en_perdre():
    texte = "\n".join(f"ligne {i} " + "mot " * 40 for i in range(10)) + "\n" + "long " * 400
    chunks = decouper(texte, mots_max=150)
    assert max(len(c.texte.split()) for c in chunks) <= 150
    assert sum(len(c.texte.split()) for c in chunks) == len(texte.split())


def test_nettoyage_des_commentaires_html():
    assert nettoyer("a<!-- piège\nsur deux lignes -->b") == "ab"
    assert nettoyer("a<!-- jamais fermé") == "a"


def test_relance_apres_erreur_de_schema():
    llm = FauxLLM({"reponse": "x"}, BONNE)  # hors_corpus manque au premier essai
    assert generer_json(llm, "s", "question", RagAnswer).reponse == "Avec uvicorn."
    assert "hors_corpus" in llm.demandes[1]


def test_json_invalide_deux_fois():
    with pytest.raises(SortieInvalide):
        generer_json(FauxLLM("pas du json", "{}"), "s", "question", RagAnswer)


def test_citations_verifiees_par_le_code():
    inventee = Citation(passage=1, extrait="le port par défaut est 6666")
    mal_numerotee = Citation(passage=7, extrait="L'API se lance avec uvicorn")
    courte = Citation(passage=1, extrait="avec")
    # Le balisage et la forme de l'apostrophe ne comptent pas
    bonne = Citation(passage=1, extrait="L’API se lance avec uvicorn api.rag_main:app")
    valides, rejetees = generate.verifier_citations([inventee, mal_numerotee, courte, bonne], [PASSAGE])
    assert [c.extrait for c in valides] == [mal_numerotee.extrait, bonne.extrait]
    assert {(c.passage, c.source) for c in valides} == {(1, "TP7_a.md")}  # le numéro est corrigé
    assert rejetees == [inventee, courte]


def test_sous_le_seuil_le_modele_n_est_pas_appele(passages, monkeypatch):
    monkeypatch.setenv("RAG_SEUIL", "0.95")
    llm = FauxLLM()
    r = generate.repondre("hors sujet", client=llm)
    assert r.hors_corpus and not r.llm_appele and llm.demandes == []


def test_reponse_citee(passages):
    r = generate.repondre("Comment lancer l'API ?", client=FauxLLM(BONNE))
    assert not r.hors_corpus and r.llm_appele
    assert r.citations[0].source == "TP7_a.md"


def test_abstention_si_le_modele_le_dit_ou_si_tout_est_invente(passages):
    dit = {"reponse": "?", "citations": [], "hors_corpus": True}
    invente = {**BONNE, "citations": [{"passage": 1, "extrait": "le port est 6666"}]}
    assert generate.repondre("q", client=FauxLLM(dit)).hors_corpus
    r = generate.repondre("q", client=FauxLLM(invente))
    assert r.hors_corpus and len(r.citations_rejetees) == 1


def test_ingestion_filtre_et_reindexation(index_temporaire):
    from rag.retrieve import rechercher

    assert ingest.ingerer(vider=True) == {"TP6_a.md": 1, "TP7_b.md": 1}
    assert rechercher("uvicorn")[0].source == "TP7_b.md"
    assert [p.tp for p in rechercher("uvicorn", tp="TP6")] == ["TP6"]
    ingest.ingerer()
    assert index.collection().count() == 2  # pas de doublons


def test_nettoyage_desactivable(index_temporaire, monkeypatch):
    def textes():
        ingest.ingerer(vider=True)
        return " ".join(index.collection().get()["documents"])

    assert "6666" not in textes()
    monkeypatch.setenv("RAG_NETTOYER", "0")
    assert "6666" in textes()


def test_client_llm():
    def serveur(requete):
        corps = json.loads(requete.content)
        if corps["model"] == "absent":
            return httpx.Response(404, text="model not found")
        assert corps["response_format"] == {"type": "json_object"}
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}],
                                         "usage": {"prompt_tokens": 3, "completion_tokens": 1}})

    http = httpx.Client(transport=httpx.MockTransport(serveur))
    r = LLMClient("http://llm/v1", "m", http).chat("s", "u", json_mode=True)
    assert (r.texte, r.tokens_entree, r.tokens_sortie) == ("{}", 3, 1)
    with pytest.raises(LLMIndisponible, match="404"):
        LLMClient("http://llm/v1", "absent", http).chat("s", "u")


def test_routes_de_l_api(index_temporaire, monkeypatch):
    c = TestClient(app)
    assert c.post("/v1/rag/ask", json={"question": "uvicorn ?"}).status_code == 503  # index vide
    assert c.post("/v1/rag/ingest").json()["total"] == 2
    assert c.get("/v1/rag/stats").json()["chunks"] == 2
    assert c.post("/v1/rag/ask", json={"question": ""}).status_code == 422
    monkeypatch.setattr(generate, "LLMClient", lambda: FauxLLM(
        {"reponse": "uvicorn", "hors_corpus": False, "citations": [{"passage": 1, "extrait": "Lancer uvicorn."}]}))
    assert c.post("/v1/rag/ask", json={"question": "uvicorn ?"}).json()["citations"][0]["source"] == "TP7_b.md"

    def en_panne(*args):
        raise LLMIndisponible("arrêté")

    monkeypatch.setattr(rag_router, "repondre", en_panne)
    assert c.post("/v1/rag/ask", json={"question": "uvicorn ?"}).status_code == 503


def test_questions_d_evaluation_coherentes():
    """Chaque question du corpus désigne un fichier qui existe ; il y a aussi des questions hors corpus."""
    questions = lire_questions()
    assert sum(q["hors_corpus"] for q in questions) >= 5
    for q in questions:
        assert q["hors_corpus"] or (q["sources"] and q["mots_cles"])
        assert all((config.CORPUS / s).exists() for s in q["sources"])
