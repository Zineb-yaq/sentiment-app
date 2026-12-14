"""Conformité des fichiers Docker (TP6). Rien n'est construit : ces tests tournent aussi sans Docker."""
import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]


def lire(nom: str) -> str:
    return (RACINE / nom).read_text(encoding="utf-8")


def instructions(nom: str) -> list[str]:
    """Les instructions du Dockerfile, une par ligne, sans commentaires."""
    texte = lire(nom).replace("\\\n", " ")
    return [li.strip() for li in texte.splitlines() if li.strip() and not li.startswith("#")]


@pytest.fixture(scope="module")
def compose() -> dict:
    return yaml.safe_load(lire("docker-compose.yml"))


@pytest.mark.parametrize("motif", [".venv", ".env", ".git", "models/"])
def test_dockerignore_exclut(motif):
    assert motif in lire(".dockerignore").splitlines()


def test_env_ignore_par_git_et_exemple_fourni():
    assert ".env" in lire(".gitignore").splitlines()
    for cle in ("API_PORT", "UI_PORT", "UVICORN_LOG_LEVEL"):
        assert f"{cle}=" in lire(".env.example")


def test_chemin_du_modele_configurable(monkeypatch, tmp_path):
    from sentiment_app import predict

    monkeypatch.delenv("SENTIMENT_MODELE", raising=False)
    monkeypatch.setenv("MODEL_PATH", str(tmp_path / "m.joblib"))
    assert predict.chemin_modele() == tmp_path / "m.joblib"


@pytest.mark.parametrize("dockerfile", ["Dockerfile", "etapes/Dockerfile.v2"])
def test_cache_dependances_avant_code(dockerfile):
    lignes = instructions(dockerfile)
    pip = next(i for i, li in enumerate(lignes) if li.startswith("RUN pip install"))
    code = next(i for i, li in enumerate(lignes) if li.startswith("COPY api"))
    assert pip < code


@pytest.mark.parametrize("dockerfile", ["Dockerfile", "ui/Dockerfile"])
def test_pip_sans_cache(dockerfile):
    assert "PIP_NO_CACHE_DIR=1" in lire(dockerfile)


@pytest.mark.parametrize("dockerfile", ["Dockerfile", "ui/Dockerfile"])
def test_utilisateur_non_root(dockerfile):
    utilisateurs = [li.split()[1] for li in instructions(dockerfile) if li.startswith("USER ")]
    assert utilisateurs and utilisateurs[-1] not in ("root", "0")


@pytest.mark.parametrize("dockerfile", ["Dockerfile", "ui/Dockerfile"])
def test_healthcheck_present(dockerfile):
    assert any(li.startswith("HEALTHCHECK") for li in instructions(dockerfile))


def test_commande_forme_exec_et_ecoute_partout():
    cmd = [li for li in instructions("Dockerfile") if li.startswith("CMD")][-1]
    assert cmd.startswith("CMD [") and "0.0.0.0" in cmd


def test_construction_en_deux_etapes():
    lignes = instructions("Dockerfile")
    assert sum(li.startswith("FROM ") for li in lignes) == 2
    assert any(li.startswith("COPY --from=builder") for li in lignes)


def test_aucun_secret_dans_les_dockerfiles():
    for nom in ("Dockerfile", "ui/Dockerfile", "docker-compose.yml"):
        assert not re.search(r"(API_KEY|PASSWORD|SECRET|TOKEN)\s*[=:]", lire(nom))


def test_modele_monte_en_lecture_seule(compose):
    assert "./models:/models:ro" in compose["services"]["api"]["volumes"]


def test_ui_attend_une_api_saine(compose):
    ui = compose["services"]["ui"]
    assert ui["depends_on"]["api"]["condition"] == "service_healthy"
    assert ui["environment"]["API_URL"] == "http://api:8000"


def test_mlflow_facultatif_et_persistant(compose):
    assert compose["services"]["mlflow"]["profiles"] == ["tracking"]
    assert "mlflow-data" in compose["volumes"]


def test_versions_docker_identiques_a_celles_du_projet():
    """Le modèle sauvegardé ne se relit qu'avec la même version de scikit-learn."""
    projet = set(lire("requirements.txt").splitlines())
    for nom in ("requirements-api.txt", "ui/requirements.txt"):
        for ligne in lire(nom).splitlines():
            if ligne and not ligne.startswith("#"):
                assert ligne in projet, f"{nom} : {ligne} absent de requirements.txt"
