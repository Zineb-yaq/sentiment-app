"""Tests aux limites du contrat d'entrée (TP4, étape B). À COMPLÉTER.

PredictRequest promet un champ « text », chaîne de 1 à 2000 caractères.
Ce fichier vérifie cette promesse à ses frontières, puis au hasard (hypothesis).
"""
import json
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

MODELE = Path(__file__).resolve().parents[1] / "models" / "sentiment.joblib"
pytestmark = pytest.mark.skipif(not MODELE.exists(), reason="modèle non produit : python src/train.py")


@pytest.fixture(scope="module")
def client():
    """Portée « module » : l'API démarre une fois pour tout le fichier (hypothesis l'exige)."""
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as c:  # le « with » exécute le lifespan : le modèle est chargé
        yield c


def en_json(valeur: object) -> bytes:
    """Corps de requête JSON, sous forme d'octets : permet aussi d'envoyer un corps invalide."""
    return json.dumps(valeur).encode("utf-8")


CAS = [
    pytest.param(en_json({"text": ""}), 422, id="texte-vide"),
    pytest.param(en_json({"text": "   "}), 422, id="texte-espaces"),
    # \x85 (NEL) n'est pas un espace visible, mais str.strip() le retire : texte vide pour predict()
    pytest.param(en_json({"text": "\x85"}), 422, id="blanc-unicode"),
    pytest.param(en_json({"text": "a"}), 200, id="un-caractere"),
    pytest.param(en_json({"text": "a" * 2000}), 200, id="2000-caracteres"),
    pytest.param(en_json({"text": "a" * 2001}), 422, id="2001-caracteres"),
    pytest.param(en_json({}), 422, id="champ-absent"),
    pytest.param(en_json({"text": 42}), 422, id="champ-nombre"),
    pytest.param(b"pas du json", 422, id="corps-non-json"),
]

ETIQUETTES = {"POSITIVE", "NEGATIVE", "INDETERMINE"}


def verifier_forme_422(reponse) -> None:
    """Un 422 porte la liste d'erreurs standard de FastAPI : des objets loc, msg, type."""
    detail = reponse.json()["detail"]
    assert isinstance(detail, list) and detail, f"detail n'est pas une liste : {detail!r}"
    for erreur in detail:
        assert {"loc", "msg", "type"} <= erreur.keys()


@pytest.mark.parametrize("corps, code_attendu", CAS)
def test_frontieres_du_contrat(client, corps, code_attendu):
    reponse = client.post("/predict", content=corps, headers={"Content-Type": "application/json"})
    assert reponse.status_code == code_attendu
    if code_attendu == 422:
        verifier_forme_422(reponse)


@settings(deadline=None)
@given(texte=st.text(min_size=1, max_size=2000).filter(lambda t: t.strip()))
def test_propriete_texte_non_blanc(client, texte):
    reponse = client.post("/predict", json={"text": texte})
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["label"] in ETIQUETTES
    assert 0 <= corps["score"] <= 1


# Tous les caractères que str.strip() retire : espaces, tabulations, mais aussi \x85,  ...
BLANCS = "".join(chr(i) for i in range(0x110000) if chr(i).isspace())


@settings(deadline=None)
@given(texte=st.text(alphabet=BLANCS, min_size=1, max_size=50))
def test_propriete_texte_blanc(client, texte):
    reponse = client.post("/predict", json={"text": texte})
    assert reponse.status_code == 422
    verifier_forme_422(reponse)
