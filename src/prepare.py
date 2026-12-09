#!/usr/bin/env python
"""Nettoie le jeu d'avis puis le découpe en entraînement et test (étape prepare du pipeline DVC).

Usage : python src/prepare.py data/demo_reviews.csv
Produit : data/prepared/train.csv et data/prepared/test.csv
"""
import argparse
from pathlib import Path

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

RACINE = Path(__file__).resolve().parents[1]
PARAMS = RACINE / "params.yaml"
SORTIE = RACINE / "data" / "prepared"


def nettoyer(df: pd.DataFrame) -> pd.DataFrame:
    """Retire les avis vides et les doublons. Les espaces en trop ne comptent pas."""
    df = df.dropna(subset=["review", "label"]).copy()
    df["review"] = df["review"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    df = df[df["review"] != ""]
    return df.drop_duplicates(subset="review").reset_index(drop=True)


def preparer(df: pd.DataFrame, test_size: float, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Nettoyage puis découpage stratifié : les deux jeux gardent la même part de chaque classe."""
    df = nettoyer(df)
    train, test = train_test_split(df, test_size=test_size, random_state=seed, stratify=df["label"])
    return train.reset_index(drop=True), test.reset_index(drop=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Nettoie et découpe le jeu d'avis")
    parser.add_argument("source", type=Path, help="CSV avec les colonnes review et label")
    args = parser.parse_args()

    params = yaml.safe_load(PARAMS.read_text(encoding="utf-8"))["prepare"]
    brut = pd.read_csv(args.source)
    train, test = preparer(brut, params["test_size"], params["seed"])

    SORTIE.mkdir(parents=True, exist_ok=True)
    train.to_csv(SORTIE / "train.csv", index=False)
    test.to_csv(SORTIE / "test.csv", index=False)
    retires = len(brut) - len(train) - len(test)
    print(f"{retires} avis retirés (vides ou doublons)")
    print(f"train : {len(train)} avis, test : {len(test)} avis -> {SORTIE.relative_to(RACINE).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
