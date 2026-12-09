#!/usr/bin/env python
"""Promeut le meilleur run de l'expérience sentiment-app dans le registre de modèles.

Cherche le run terminé au meilleur f1_macro, le compare au seuil promote.min_f1 de params.yaml,
puis l'enregistre sous le nom sentiment et lui pose l'alias champion.
Code de retour : 0 si promu, 1 si refusé (ou aucun run).

Usage : python src/promote.py
"""
import os
import sys
from pathlib import Path

import mlflow
import yaml
from mlflow.tracking import MlflowClient

RACINE = Path(__file__).resolve().parents[1]
PARAMS = RACINE / "params.yaml"
EXPERIENCE = "sentiment-app"


def promouvoir(min_f1: float, nom: str = "sentiment", alias: str = "champion",
               experience: str = EXPERIENCE) -> dict:
    """Renvoie un dict : promu (bool), f1, run_id et, si promu, version."""
    client = MlflowClient()
    exp = client.get_experiment_by_name(experience)
    if exp is None:
        return {"promu": False, "f1": None, "run_id": None, "raison": f"expérience {experience} absente"}

    runs = client.search_runs(
        [exp.experiment_id],
        filter_string="attributes.status = 'FINISHED'",
        order_by=["metrics.f1_macro DESC"],
        max_results=1,
    )
    if not runs:
        return {"promu": False, "f1": None, "run_id": None, "raison": "aucun run terminé"}

    meilleur = runs[0]
    f1 = meilleur.data.metrics["f1_macro"]
    run_id = meilleur.info.run_id
    if f1 < min_f1:
        return {"promu": False, "f1": f1, "run_id": run_id, "raison": f"F1 {f1:.4f} < seuil {min_f1}"}

    version = mlflow.register_model(f"runs:/{run_id}/model", nom)
    client.set_registered_model_alias(nom, alias, version.version)
    return {"promu": True, "f1": f1, "run_id": run_id, "version": int(version.version)}


def main() -> int:
    uri = os.environ.get("MLFLOW_TRACKING_URI") or f"sqlite:///{(RACINE / 'mlflow.db').as_posix()}"
    mlflow.set_tracking_uri(uri)
    params = yaml.safe_load(PARAMS.read_text(encoding="utf-8"))["promote"]
    res = promouvoir(params["min_f1"], params["model_name"], params["alias"])
    if res["promu"]:
        print(f"Promu : version {res['version']} (F1 {res['f1']:.4f}, run {res['run_id']})")
        return 0
    if res["f1"] is None:
        print(f"Refusé : {res['raison']}", file=sys.stderr)
    else:
        print(f"Refusé : F1 {res['f1']:.4f} < seuil {params['min_f1']} (run {res['run_id']})")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
