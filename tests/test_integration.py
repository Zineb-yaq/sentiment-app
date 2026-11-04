"""Tests d'intégration : l'API telle qu'elle tourne vraiment (TP4, étape D).

Les tests du TP3 vérifient des réponses ; ceux-ci vérifient le démarrage de l'API
et son comportement quand le modèle manque ou tombe en panne.
"""
import sys
from pathlib import Path

import pytest

MODELE = Path(__file__).resolve().parents[1] / "models" / "sentiment.joblib"
pytestmark = pytest.mark.skipif(not MODELE.exists(), reason="modèle non produit : python src/train.py")


def test_demarrage_reel_charge_le_modele():
    """D.1 (donné en exemple) : un client ouvert par « with » exécute le lifespan."""
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as client:
        reponse = client.get("/health")
    assert reponse.status_code == 200
    assert "TP2" in reponse.json()["model"]


def test_modele_absent_refuse_de_demarrer(monkeypatch, tmp_path):
    """D.2 : sans fichier de modèle, l'API ne démarre pas (le contrôle T20, automatisé)."""
    from fastapi.testclient import TestClient

    from api.main import app
    from api.model import charger_modele

    predict = sys.modules[charger_modele.__module__]  # sentiment_app/predict.py, importé par api/model.py
    monkeypatch.setattr(predict, "MODELE", tmp_path / "absent.joblib")
    predict.charger_modele.cache_clear()  # sinon le modèle déjà en cache masque l'absence
    try:
        with pytest.raises(FileNotFoundError, match=r"modèle introuvable : .*absent\.joblib"):
            with TestClient(app):
                pass
    finally:
        predict.charger_modele.cache_clear()  # le prochain test recharge le vrai modèle


def test_modele_non_charge_503(monkeypatch):
    """D.3 : l'API démarrée, modèle retiré de app.state : 503 sur /health et /predict."""
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as client:
        monkeypatch.setattr(app.state, "classifier", None)
        sante = client.get("/health")
        prediction = client.post("/predict", json={"text": "Très satisfait"})
    assert sante.status_code == 503
    assert prediction.status_code == 503
    assert prediction.json()["detail"] == "Modèle non chargé"


class ModeleEnPanne:
    """Remplace le classifier : sa prédiction lève l'exception donnée."""

    model_name = "modèle en panne (test)"

    def __init__(self, erreur: Exception) -> None:
        self.erreur = erreur

    def predict(self, text: str):
        raise self.erreur


@pytest.mark.parametrize("erreur", [RuntimeError("bug interne"), ValueError("bug interne")],
                         ids=["RuntimeError", "ValueError"])
def test_modele_en_panne_500_sans_message_interne(monkeypatch, erreur):
    """D.4 : une panne du modèle répond 500, quelle que soit l'exception, sans fuite du message."""
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as client:
        monkeypatch.setattr(app.state, "classifier", ModeleEnPanne(erreur))
        reponse = client.post("/predict", json={"text": "Très satisfait"})
    assert reponse.status_code == 500
    assert reponse.json()["detail"] == "Erreur interne du serveur"
    assert "bug interne" not in reponse.text


def test_etiquettes_inconnues_refuse_de_demarrer(monkeypatch):
    """E.3 : un modèle aux classes hors de la correspondance empêche le démarrage."""
    from fastapi.testclient import TestClient

    import api.model
    from api.main import app

    class ModeleTroisClasses:
        classes_ = ["negative", "neutral", "positive"]

    monkeypatch.setattr(api.model, "charger_modele", lambda: ModeleTroisClasses())
    with pytest.raises(ValueError, match="neutral"):
        with TestClient(app):
            pass
