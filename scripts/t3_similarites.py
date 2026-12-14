"""T3 : matrice de similarités entre quelques phrases."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np

from rag.index import encoder

PHRASES = ["Comment lancer l'API ?", "Démarrer le serveur uvicorn", "How do I start the API?",
           "Construire une image Docker", "Une recette de tajine au poulet"]
v = np.array(encoder(PHRASES))
print("      " + "  ".join(f"({i})" for i in range(1, len(PHRASES) + 1)))
for i, ligne in enumerate(v @ v.T, start=1):
    print(f"({i})  " + " ".join(f"{s:.2f}" for s in ligne) + f"  {PHRASES[i - 1]}")
