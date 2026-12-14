"""Découpage d'un document Markdown : par titres, puis par tranches de 150 mots."""
import re
from dataclasses import dataclass

MOTS_MAX = 150
TITRE = re.compile(r"^(#{1,6})\s+(.*)$")


@dataclass
class Chunk:
    titre: str
    texte: str


def nettoyer(texte: str) -> str:
    """Retire les commentaires HTML : invisibles pour un lecteur, mais lus par le modèle."""
    return re.sub(r"<!--.*?(-->|\Z)", "", texte, flags=re.DOTALL)


def _sections(texte: str) -> list[tuple[str, list[str]]]:
    """(chemin des titres, lignes). Un « # » dans un bloc de code n'est pas un titre."""
    sections: list[tuple[str, list[str]]] = [("", [])]
    chemin: list[tuple[int, str]] = []
    dans_code = False
    for ligne in texte.splitlines():
        if ligne.lstrip().startswith("```"):
            dans_code = not dans_code
        m = None if dans_code else TITRE.match(ligne)
        if m:
            niveau = len(m.group(1))
            chemin = [(n, t) for n, t in chemin if n < niveau] + [(niveau, m.group(2).strip())]
            sections.append((" > ".join(t for _, t in chemin), []))
        else:
            sections[-1][1].append(ligne)
    return sections


def decouper(texte: str, mots_max: int = MOTS_MAX) -> list[Chunk]:
    """Les lignes restent entières ; seule une ligne plus longue que la limite est coupée."""
    chunks = []
    for titre, lignes in _sections(texte):
        morceaux: list[str] = []
        for ligne in lignes:
            mots = ligne.split()
            if len(mots) <= mots_max:
                morceaux.append(ligne)
            else:
                morceaux += [" ".join(mots[i:i + mots_max]) for i in range(0, len(mots), mots_max)]
        tampon: list[str] = []
        compte = 0
        for morceau in morceaux:
            n = len(morceau.split())
            if compte and compte + n > mots_max:
                chunks.append(Chunk(titre, "\n".join(tampon).strip()))
                tampon, compte = [], 0
            tampon.append(morceau)
            compte += n
        if compte:
            chunks.append(Chunk(titre, "\n".join(tampon).strip()))
    return chunks
