"""Entraînement et journal MLflow (TP MLflow et DVC).

Chaque test qui touche MLflow écrit dans une base SQLite temporaire, jamais dans mlflow.db du dépôt.
"""
import sys

import mlflow
import pandas as pd
import pytest

import train

AVIS = pd.DataFrame({
    "review": [f"livraison rapide produit parfait {i}" for i in range(15)]
    + [f"produit cassé service absent {i}" for i in range(15)],
    "label": ["positive"] * 15 + ["negative"] * 15,
})


@pytest.fixture
def suivi_temporaire(tmp_path, monkeypatch):
    """Base de suivi, artefacts, modèle et métriques dans tmp_path."""
    monkeypatch.chdir(tmp_path)  # les artefacts MLflow vont dans ./mlruns
    monkeypatch.setenv("MLFLOW_TRACKING_URI", f"sqlite:///{tmp_path.as_posix()}/mlflow.db")
    monkeypatch.delenv("MLFLOW_RUN_ID", raising=False)
    prepare = tmp_path / "prepared"
    prepare.mkdir()
    AVIS.to_csv(prepare / "train.csv", index=False)
    AVIS.to_csv(prepare / "test.csv", index=False)
    monkeypatch.setattr(train, "PREPARE", prepare)
    monkeypatch.setattr(train, "MODELE", tmp_path / "models" / "sentiment.joblib")
    monkeypatch.setattr(train, "METRIQUES", tmp_path / "models" / "metrics.json")
    yield tmp_path
    mlflow.set_tracking_uri(None)


def test_ngram_max_inferieur_a_1_refuse():
    with pytest.raises(ValueError):
        train.construire_pipeline(0, 2, 42)


def test_ngram_max_agrandit_le_vocabulaire():
    p1, _ = train.entrainer(AVIS, AVIS, 1, 1, 42)
    p3, _ = train.entrainer(AVIS, AVIS, 3, 1, 42)
    assert len(p3.named_steps["tfidf"].vocabulary_) > len(p1.named_steps["tfidf"].vocabulary_)


def test_f1_entre_0_et_1():
    _, rapport = train.entrainer(AVIS, AVIS, 2, 1, 42)
    assert 0.0 <= rapport["macro avg"]["f1-score"] <= 1.0


def lancer(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["train.py", *args])
    assert train.main() == 0
    return mlflow.search_runs(experiment_names=[train.EXPERIENCE])


def test_run_journalise(suivi_temporaire, monkeypatch):
    runs = lancer(monkeypatch)
    assert len(runs) == 1
    run = runs.iloc[0]
    assert run["status"] == "FINISHED"
    assert run["params.ngram_max"] == "3"  # params.yaml du dépôt
    assert 0.0 <= run["metrics.f1_macro"] <= 1.0
    assert (suivi_temporaire / "models" / "metrics.json").exists()
    modele = mlflow.pyfunc.load_model(f"runs:/{run['run_id']}/model")
    assert set(modele.predict(["livraison rapide produit parfait"])) <= {"positive", "negative"}


def test_option_ngram_max(suivi_temporaire, monkeypatch):
    runs = lancer(monkeypatch, "--ngram-max", "1")
    assert runs.iloc[0]["params.ngram_max"] == "1"
    assert runs.iloc[0]["tags.mlflow.runName"] == "tfidf-logreg-ngram1"
