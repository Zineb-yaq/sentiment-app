#!/usr/bin/env python
"""Entraîne le modèle de sentiment et journalise le run dans MLflow.

Usage :
  python src/prepare.py data/demo_reviews.csv   # d'abord : data/prepared/
  python src/train.py                           # réglages de params.yaml
  python src/train.py --ngram-max 3             # remplace train.ngram_max (MLflow Projects)
  python src/train.py --allocine                # vrai jeu public : 20 000 avis Allociné

Produit : models/sentiment.joblib et models/metrics.json, plus un run dans l'expérience sentiment-app.
La base de suivi est MLFLOW_TRACKING_URI, sinon sqlite:///mlflow.db à la racine du dépôt.
"""
import argparse
import json
import os
from datetime import date
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

RACINE = Path(__file__).resolve().parents[1]
PARAMS = RACINE / "params.yaml"
PREPARE = RACINE / "data" / "prepared"
URL_ALLOCINE = (
    "https://huggingface.co/datasets/tblard/allocine/resolve/main/"
    "allocine/validation-00000-of-00001.parquet"
)
MODELE = RACINE / "models" / "sentiment.joblib"
METRIQUES = RACINE / "models" / "metrics.json"
EXPERIENCE = "sentiment-app"
SEUIL_F1 = 0.85


def lire_params() -> dict:
    return yaml.safe_load(PARAMS.read_text(encoding="utf-8"))["train"]


def charger(allocine: bool) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    if allocine:
        df = pd.read_parquet(URL_ALLOCINE)
        df["label"] = df["label"].map({0: "negative", 1: "positive"})
        df = df[["review", "label"]].dropna()
        train, test = train_test_split(df, test_size=0.2, random_state=42, stratify=df["label"])
        return train, test, "allocine"
    if not (PREPARE / "train.csv").exists():
        raise SystemExit("data/prepared/ absent : lancez python src/prepare.py data/demo_reviews.csv "
                         "(ou dvc repro)")
    return pd.read_csv(PREPARE / "train.csv"), pd.read_csv(PREPARE / "test.csv"), "demo"


def construire_pipeline(ngram_max: int, min_df: int, seed: int) -> Pipeline:
    """Vectoriseur et modèle dans un seul objet : la même transformation
    s'applique forcément à l'entraînement et en production."""
    if ngram_max < 1:
        raise ValueError(f"ngram_max doit valoir au moins 1, reçu {ngram_max}")
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, ngram_max), min_df=min_df, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed)),
    ])


def entrainer(train: pd.DataFrame, test: pd.DataFrame, ngram_max: int, min_df: int,
              seed: int) -> tuple[Pipeline, dict]:
    """Ajuste le pipeline sur train et renvoie le rapport de classification sur test."""
    pipeline = construire_pipeline(ngram_max, min_df, seed)
    pipeline.fit(train["review"], train["label"])
    rapport = classification_report(test["label"], pipeline.predict(test["review"]),
                                    output_dict=True, zero_division=0)
    return pipeline, rapport


def configurer_mlflow() -> None:
    uri = os.environ.get("MLFLOW_TRACKING_URI") or f"sqlite:///{(RACINE / 'mlflow.db').as_posix()}"
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(EXPERIENCE)


def main() -> int:
    parser = argparse.ArgumentParser(description="Entraîne le modèle et journalise le run")
    parser.add_argument("--allocine", action="store_true", help="utiliser le jeu public Allociné")
    parser.add_argument("--ngram-max", type=int, default=None, help="remplace train.ngram_max")
    args = parser.parse_args()

    params = lire_params()
    if args.ngram_max is not None:
        params["ngram_max"] = args.ngram_max

    train, test, source = charger(args.allocine)
    print(f"Source : {source}, {len(train)} avis d'entraînement, {len(test)} de test")
    pipeline, rapport = entrainer(train, test, params["ngram_max"], params["min_df"], params["seed"])
    f1 = rapport["macro avg"]["f1-score"]
    vocabulaire = len(pipeline.named_steps["tfidf"].vocabulary_)
    print(f"Vocabulaire : {vocabulaire} termes")

    MODELE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODELE)
    METRIQUES.write_text(json.dumps({
        "source": source,
        "date": date.today().isoformat(),
        "n_train": len(train),
        "n_test": len(test),
        "ngram_max": params["ngram_max"],
        "f1_macro": round(f1, 4),
        "accuracy": round(rapport["accuracy"], 4),
        "recall_negative": round(rapport["negative"]["recall"], 4),
        "seuil_f1": SEUIL_F1,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    configurer_mlflow()
    # Lancé par « mlflow run », le run existe déjà (MLFLOW_RUN_ID) : MLflow lui a donné son nom.
    nom = None if os.environ.get("MLFLOW_RUN_ID") else f"tfidf-logreg-ngram{params['ngram_max']}"
    with mlflow.start_run(run_name=nom) as run:
        for cle in ("ngram_max", "min_df", "seed"):
            mlflow.log_param(cle, params[cle])
        mlflow.log_param("source", source)
        mlflow.log_param("n_train", len(train))
        mlflow.log_metric("f1_macro", f1)
        mlflow.log_metric("accuracy", rapport["accuracy"])
        mlflow.log_metric("vocabulaire", vocabulaire)
        mlflow.log_artifact(str(METRIQUES))
        mlflow.sklearn.log_model(pipeline, artifact_path="model")

    print(f"F1 macro (test) : {f1:.4f} | run MLflow : {run.info.run_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
