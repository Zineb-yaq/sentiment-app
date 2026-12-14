#!/usr/bin/env python
"""Test de réception de la pile Docker Compose (TP6) : neuf vérifications, puis arrêt.

Usage : python scripts/smoke_test.py [--keep] [--no-build]
  --keep      laisse la pile démarrée
  --no-build  réutilise les images existantes
Code de retour : 0 si tout réussit, 1 sinon.
"""
import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
resultats: list[bool] = []


def verifier(nom: str, ok: bool, detail: str = "") -> None:
    resultats.append(ok)
    print(f"[{'OK' if ok else 'ECHEC'}] {nom}" + (f" : {detail}" if detail else ""))


def compose(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", "compose", *args], cwd=RACINE, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def lire_port(nom: str, defaut: int) -> int:
    """Le port publié, tel que Compose le lit dans .env."""
    env = RACINE / ".env"
    if env.exists():
        for ligne in env.read_text(encoding="utf-8-sig").splitlines():
            if ligne.startswith(f"{nom}="):
                return int(ligne.split("=", 1)[1])
    return defaut


def http(url: str, corps: dict | None = None) -> tuple[int, str]:
    donnees = json.dumps(corps).encode("utf-8") if corps is not None else None
    requete = urllib.request.Request(url, data=donnees, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(requete, timeout=10) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")
    except OSError as e:
        return 0, str(e)


def controler() -> None:
    api = f"http://127.0.0.1:{lire_port('API_PORT', 8000)}"
    ui = f"http://127.0.0.1:{lire_port('UI_PORT', 8501)}"

    code, corps = http(f"{api}/health")
    verifier("GET /health répond 200", code == 200, corps)
    logs = compose("logs", "api").stdout
    verifier("modèle chargé depuis le volume", "/models/sentiment.joblib" in logs)

    for texte, attendu in [("Livraison rapide, produit conforme, très satisfait", "POSITIVE"),
                           ("Produit cassé à l'arrivée, aucune réponse du service client", "NEGATIVE")]:
        code, corps = http(f"{api}/predict", {"text": texte})
        label = json.loads(corps).get("label") if code == 200 else None
        verifier(f"POST /predict rend {attendu}", label == attendu, corps)

    code, _ = http(f"{api}/predict", {"text": ""})
    verifier("texte vide refusé", code == 422, f"code {code}")
    code, corps = http(f"{ui}/_stcore/health")
    verifier("interface Streamlit", code == 200, corps.strip())

    uid = compose("exec", "-T", "api", "id", "-u").stdout.strip()
    verifier("utilisateur non root", uid not in ("", "0"), f"uid {uid}")
    fichiers = compose("exec", "-T", "api", "ls", "-a", "/app").stdout.split()
    verifier("aucun .env ni .venv dans l'image",
             "api" in fichiers and not {".env", ".venv"} & set(fichiers), " ".join(fichiers))


def main() -> int:
    parser = argparse.ArgumentParser(description="Test de réception de la pile Compose")
    parser.add_argument("--keep", action="store_true", help="laisser la pile démarrée")
    parser.add_argument("--no-build", action="store_true", help="réutiliser les images")
    args = parser.parse_args()

    demarrage = compose("up", "-d", "--wait", *([] if args.no_build else ["--build"]))
    verifier("docker compose up --wait", demarrage.returncode == 0)
    if demarrage.returncode == 0:
        controler()
    else:
        print(demarrage.stderr[-2000:], file=sys.stderr)
    if not args.keep:
        compose("down")
    print(f"Résultat : {sum(resultats)}/9 vérifications réussies")
    return 0 if len(resultats) == 9 and all(resultats) else 1


if __name__ == "__main__":
    raise SystemExit(main())
