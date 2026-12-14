"""Routes du RAG (TP7) : POST /v1/rag/ask, POST /v1/rag/ingest, GET /v1/rag/stats."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from llm.client import LLMIndisponible
from rag import config, index
from rag.generate import repondre
from rag.ingest import ingerer
from rag.schemas import RagResponse

router = APIRouter(prefix="/v1/rag", tags=["RAG"])


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    k: int = Field(4, ge=1, le=10, description="Nombre de passages")
    tp: str | None = Field(None, pattern=r"^TP\d+$", description="Limite la recherche à un TP")


class IngestResponse(BaseModel):
    fichiers: dict[str, int] = Field(..., description="Nombre de chunks par fichier")
    total: int


class StatsResponse(BaseModel):
    chunks: int
    modele_llm: str
    modele_embedding: str
    seuil: float


@router.post("/ask", response_model=RagResponse, summary="Poser une question sur les TP")
def ask(requete: AskRequest) -> RagResponse:
    """Réponse citée, ou abstention (hors_corpus). 503 : index vide ou modèle injoignable."""
    if not index.collection().count():
        raise HTTPException(status_code=503, detail="Index vide : python -m rag.ingest")
    try:
        return repondre(requete.question, requete.k, requete.tp)
    except LLMIndisponible as e:
        raise HTTPException(status_code=503, detail=f"Modèle de langage indisponible : {e}") from None


@router.post("/ingest", response_model=IngestResponse, summary="Réindexer data/corpus")
def ingest() -> IngestResponse:
    bilan = ingerer(vider=True)
    return IngestResponse(fichiers=bilan, total=sum(bilan.values()))


@router.get("/stats", response_model=StatsResponse, summary="État de l'index")
def stats() -> StatsResponse:
    return StatsResponse(chunks=index.collection().count(), modele_llm=config.llm_model(),
                         modele_embedding=config.emb_model(), seuil=config.seuil())
