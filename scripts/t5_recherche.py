"""T5 : recherche seule. Usage : python scripts/t5_recherche.py "question" [TP7]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.retrieve import rechercher

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
for p in rechercher(sys.argv[1], tp=sys.argv[2] if len(sys.argv) > 2 else None):
    print(f"{p.score:.3f}  {p.id}  {p.titre}\n       {' '.join(p.texte.split())[:110]}")
