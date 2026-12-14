"""T1 : un appel au modèle local, avec sa latence et ses tokens. Usage : python scripts/t1_appel.py ["question"]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm.client import LLMClient

question = " ".join(sys.argv[1:]) or "Explique en une phrase ce qu'est une API REST."
client = LLMClient()
for essai in ("premier appel", "second appel"):
    r = client.chat("Tu réponds en français, brièvement.", question)
    print(f"[{essai}] {r.latence_s:.1f} s, {r.tokens_entree} tokens lus, {r.tokens_sortie} écrits "
          f"({r.tokens_sortie / r.latence_s:.0f} tokens/s)")
print(r.texte)
