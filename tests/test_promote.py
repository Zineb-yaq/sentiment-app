"""Promotion dans le registre de modèles (TP MLflow et DVC)."""
import mlflow
import mlflow.sklearn
import pytest
from mlflow.tracking import MlflowClient

import promote
import train
from tests.test_mlflow_tracking import AVIS


@pytest.fixture
def registre(tmp_path, monkeypatch):
    """Deux runs terminés, F1 0.70 et 0.90, dans une base temporaire."""
    monkeypatch.chdir(tmp_path)
    mlflow.set_tracking_uri(f"sqlite:///{tmp_path.as_posix()}/mlflow.db")
    mlflow.set_experiment(promote.EXPERIENCE)
    pipeline, _ = train.entrainer(AVIS, AVIS, 1, 1, 42)
    ids = {}
    for f1 in (0.70, 0.90):
        with mlflow.start_run() as run:
            mlflow.log_metric("f1_macro", f1)
            mlflow.sklearn.log_model(pipeline, artifact_path="model")
        ids[f1] = run.info.run_id
    yield ids
    mlflow.set_tracking_uri(None)


def test_promotion_acceptee(registre):
    res = promote.promouvoir(0.85, "sentiment", "champion")
    assert res["promu"] and res["run_id"] == registre[0.90]
    version = MlflowClient().get_model_version_by_alias("sentiment", "champion")
    assert version.run_id == registre[0.90]
    modele = mlflow.pyfunc.load_model("models:/sentiment@champion")
    assert len(modele.predict(["produit cassé"])) == 1


def test_refus_sous_le_seuil(registre):
    res = promote.promouvoir(0.95, "sentiment", "champion")
    assert not res["promu"] and res["f1"] == pytest.approx(0.90)
    assert MlflowClient().search_registered_models() == []
