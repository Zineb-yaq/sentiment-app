"""Raccord entre l'API et le modèle entraîné au TP2.

L'API n'entraîne rien et ne connaît pas scikit-learn : elle appelle la fonction
predict() du paquet sentiment_app, qui charge le modèle une seule fois.
"""
import logging
from typing import TypedDict

from api.schemas import Etiquette
from sentiment_app.predict import MODELE, charger_modele
from sentiment_app.predict import predict as _predict

logger = logging.getLogger("uvicorn.error")

# Sous ce seuil de confiance, l'API s'abstient : un humain tranche (courbe : python src/courbe_seuil.py).
# À 0,60 sur le jeu de test du TP2 : 5 erreurs sur 7 évitées, 16 avis sur 58 vers un humain.
SEUIL_ABSTENTION = 0.60
INDETERMINE: Etiquette = "INDETERMINE"

# Étiquettes du modèle -> étiquettes du contrat. Une classe absente d'ici empêche le démarrage.
CORRESPONDANCE: dict[str, Etiquette] = {"positive": "POSITIVE", "negative": "NEGATIVE"}


class Prediction(TypedDict):
    """Ce que /predict renvoie : le même contrat que PredictResponse."""

    label: Etiquette
    score: float
    text: str


class SentimentClassifier:
    """Enveloppe du modèle TP2 avec l'interface attendue par l'API."""

    model_name = "tfidf-logreg (TP2, models/sentiment.joblib)"

    def __init__(self) -> None:
        # échoue immédiatement si le joblib manque : on ne démarre pas sans modèle
        inconnues = set(charger_modele().classes_) - set(CORRESPONDANCE)
        if inconnues:
            raise ValueError(f"étiquettes du modèle hors du contrat : {sorted(inconnues)}")

    def predict(self, text: str) -> Prediction:
        """Renvoie {'label': 'POSITIVE'|'NEGATIVE'|'INDETERMINE', 'score': float, 'text': aperçu}."""
        r = _predict(text)  # lève ValueError si le texte est vide
        label = CORRESPONDANCE[r["label"]] if r["score"] >= SEUIL_ABSTENTION else INDETERMINE
        return {"label": label, "score": r["score"], "text": text[:100]}


def load_model() -> SentimentClassifier:
    """Construit le classifier (le cache de chargement est dans sentiment_app/predict.py)."""
    classifieur = SentimentClassifier()
    logger.info("Modèle chargé depuis %s", MODELE)  # MODEL_PATH dans le conteneur
    return classifieur
