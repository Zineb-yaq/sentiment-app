"""Évaluation du RAG sur data/eval/questions.jsonl.

Usage : python -m rag.eval --recherche   # recherche seule, quelques secondes
        python -m rag.eval               # pipeline complet, plusieurs minutes
"""
import argparse
import json
import unicodedata
from pathlib import Path

from rag import config
from rag.generate import repondre
from rag.retrieve import rechercher

QUESTIONS = config.RACINE / "data" / "eval" / "questions.jsonl"
K = 4


def lire_questions(chemin: Path = QUESTIONS) -> list[dict]:
    return [json.loads(li) for li in chemin.read_text(encoding="utf-8").splitlines() if li.strip()]


def moyenne(valeurs: list) -> float | None:
    """None si rien n'a été mesuré : 0 laisserait croire à un échec."""
    return round(sum(valeurs) / len(valeurs), 3) if valeurs else None


def _plat(texte: str) -> str:
    sans_accents = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return sans_accents.lower()


def evaluer_recherche(questions: list[dict], k: int = K) -> dict:
    rappels, dedans, dehors = [], [], []
    for q in questions:
        passages = rechercher(q["question"], k)
        score = passages[0].score if passages else 0.0
        if q["hors_corpus"]:
            dehors.append(score)
            print(f"  hors   {score:.3f}  {q['question']}")
        else:
            trouve = any(p.source in q["sources"] for p in passages)
            rappels.append(trouve)
            dedans.append(score)
            print(f"  {'ok    ' if trouve else 'RATE  '} {score:.3f}  {q['question']}")
    return {f"rappel@{k}": moyenne(rappels), "score_top_min_in": min(dedans, default=None),
            "score_top_max_out": max(dehors, default=None)}


def evaluer_pipeline(questions: list[dict], k: int = K) -> dict:
    citations, fidelite, abstention, reponses = [], [], [], []
    rejetees = 0
    for q in questions:
        r = repondre(q["question"], k)
        rejetees += len(r.citations_rejetees)
        if q["hors_corpus"]:
            abstention.append(r.hors_corpus)
            etat = "abstention" if r.hors_corpus else "A REPONDU"
        else:
            reponses.append(not r.hors_corpus)
            etat = "abstention a tort" if r.hors_corpus else "repondu"
            if not r.hors_corpus:
                citations.append(any(c.source in q["sources"] for c in r.citations))
                fidelite.append(moyenne([_plat(m) in _plat(r.reponse) for m in q["mots_cles"]]))
        print(f"  [{etat}] {q['question']}\n      {r.reponse[:160]!r}")
    return {"taux_reponse": moyenne(reponses), "exactitude_citations": moyenne(citations),
            "fidelite_mots_cles": moyenne(fidelite), "abstention_hors_corpus": moyenne(abstention),
            "citations_rejetees": rejetees}


def main() -> int:
    parser = argparse.ArgumentParser(description="Évalue le RAG")
    parser.add_argument("--recherche", action="store_true", help="recherche seule, sans le modèle")
    args = parser.parse_args()
    questions = lire_questions()
    print(f"{len(questions)} questions, seuil {config.seuil()}")
    metriques = evaluer_recherche(questions)
    if not args.recherche:
        metriques |= evaluer_pipeline(questions)
    print(json.dumps(metriques, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
