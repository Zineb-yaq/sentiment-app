"""API du RAG seule, sans le modèle de sentiment : uvicorn api.rag_main:app --port 8000"""
from fastapi import FastAPI

from api.rag_router import router

app = FastAPI(title="RAG des TP", version="1.0.0")
app.include_router(router)
