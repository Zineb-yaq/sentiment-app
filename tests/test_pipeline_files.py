"""Cohérence entre dvc.yaml, params.yaml, MLproject et python_env.yaml (TP MLflow et DVC)."""
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def lire(nom: str) -> dict:
    return yaml.safe_load((RACINE / nom).read_text(encoding="utf-8"))


def test_parametres_du_pipeline_existent():
    params = lire("params.yaml")
    for etape in lire("dvc.yaml")["stages"].values():
        for cle in etape.get("params", []):
            section, nom = cle.split(".")
            assert nom in params[section], f"{cle} absent de params.yaml"


def test_ordre_des_etapes():
    etapes = lire("dvc.yaml")["stages"]
    assert "data/prepared" in etapes["prepare"]["outs"]
    assert "data/prepared" in etapes["train"]["deps"]


def test_seuil_de_promotion_raisonnable():
    assert 0.5 <= lire("params.yaml")["promote"]["min_f1"] <= 1.0


def test_mlproject_coherent():
    projet = lire("MLproject")
    entree = projet["entry_points"]["train"]
    assert "ngram_max" in entree["parameters"]
    assert "--ngram-max {ngram_max}" in entree["command"]
    assert (RACINE / projet["python_env"]).exists()
    assert str(lire("python_env.yaml")["python"]).startswith("3.11")
