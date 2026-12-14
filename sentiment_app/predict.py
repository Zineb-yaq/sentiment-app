#!/usr/bin/env python
"""Prédiction unitaire : la fonction que l'API de la semaine 3 appellera.

Usage :
  python src/predict.py "Livraison rapide, très satisfait"
  >>> from predict import predict ; predict("texte")
"""
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import TypedDict

import joblib

RACINE = Path(__file__).resolve().parents[1]


def chemin_modele() -> Path:
    """Le modèle n'est pas dans le paquet : SENTIMENT_MODELE (le paquet, TP6) ou MODEL_PATH
    (le conteneur Docker) indique où il est, sinon models/ du dépôt."""
    return Path(
        os.environ.get("SENTIMENT_MODELE")
        or os.environ.get("MODEL_PATH")
        or RACINE / "models" / "sentiment.joblib"
    )


MODELE = chemin_modele()


class PredictionModele(TypedDict):
    """Sortie brute du modèle : ses propres étiquettes ('positive', 'negative'), pas celles de l'API."""

    label: str
    score: float


@lru_cache(maxsize=1)
def charger_modele():
    """Chargé une seule fois par processus, pas à chaque appel."""
    if not MODELE.exists():
        raise FileNotFoundError(
            f"modèle introuvable : {MODELE}. Lancez python src/train.py, "
            "ou indiquez son chemin dans la variable SENTIMENT_MODELE"
        )
    return joblib.load(MODELE)


def predict(texte: str) -> PredictionModele:
    """Renvoie {'label': 'positive'|'negative', 'score': float}."""
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("texte vide")
    pipeline = charger_modele()
    etiquette = str(pipeline.predict([texte])[0])
    score = float(pipeline.predict_proba([texte]).max())
    return {"label": etiquette, "score": round(score, 4)}


URI_REGISTRE = "models:/sentiment@champion"


def charger_registre():
    """Le modèle servi par le registre MLflow (TP5). mlflow n'est importé qu'ici :
    le paquet installé n'en dépend pas."""
    import mlflow.pyfunc

    if not os.environ.get("MLFLOW_TRACKING_URI"):
        mlflow.set_tracking_uri(f"sqlite:///{(RACINE / 'mlflow.db').as_posix()}")
    return mlflow.pyfunc.load_model(URI_REGISTRE)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    if sys.argv[1] == "--registre":
        avis = sys.argv[2:]
        if not avis:
            print("indiquez au moins un avis après --registre")
            return 2
        for etiquette, texte in zip(charger_registre().predict(avis), avis, strict=True):
            print(f"{etiquette:<9}{texte}")
        return 0
    resultat = predict(" ".join(sys.argv[1:]))
    print(f"{resultat['label']} (confiance {resultat['score']:.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
