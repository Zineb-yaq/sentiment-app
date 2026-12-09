"""Étape prepare : nettoyage et découpage (TP MLflow et DVC)."""
import pandas as pd

from prepare import nettoyer, preparer


def jeu(n_par_classe: int = 20) -> pd.DataFrame:
    lignes = [(f"avis positif numéro {i}", "positive") for i in range(n_par_classe)]
    lignes += [(f"avis négatif numéro {i}", "negative") for i in range(n_par_classe)]
    return pd.DataFrame(lignes, columns=["review", "label"])


def test_nettoyer_retire_vides_et_doublons():
    df = pd.DataFrame({
        "review": ["Très bien", "Très bien", "  Très   bien ", "", "   ", None, "Nul"],
        "label": ["positive"] * 6 + ["negative"],
    })
    propre = nettoyer(df)
    assert list(propre["review"]) == ["Très bien", "Nul"]


def test_decoupage_stratifie_sans_recouvrement():
    train, test = preparer(jeu(), test_size=0.25, seed=42)
    assert len(train) + len(test) == 40
    assert set(train["review"]).isdisjoint(test["review"])
    assert (test["label"] == "positive").sum() == (test["label"] == "negative").sum()


def test_decoupage_reproductible():
    a, _ = preparer(jeu(), 0.25, 42)
    b, _ = preparer(jeu(), 0.25, 42)
    assert a.equals(b)
