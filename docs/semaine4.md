# Semaine 4 : tests approfondis et qualité, notes du binôme

> Une à deux pages. Uniquement des chiffres issus de VOS exécutions.

## 1. Couverture

- Avant (étape A) : 91 %, lignes jamais exécutées : api/main.py 49, 77 à 79 et 85 à 87.
  Au départ, pytest donne 1 failed, 54 passed, 1 skipped : l'échec est test_jeu_or_complet
  (0 avis sur 20). Nous avons 54 tests et non 51 parce que le dépôt contient aussi
  les 3 tests de l'interface de démonstration.
- Pour chacune, le comportement qu'aucun test ne vérifiait :
  ligne 49 : le 503 quand le modèle n'est pas chargé ;
  lignes 77 à 79 : le 500 quand le modèle plante pendant la prédiction ;
  lignes 85 à 87 : le lancement direct du fichier, jamais exécuté sous pytest.
- Après (étape D) : 97,73 % (seuil de 95 % atteint), sans aucune exclusion. Seules les lignes 84 à 86 de api/main.py
  restent non couvertes : le bloc `if __name__ == "__main__":`, jamais exécuté sous pytest. Le 503 (ligne 49) et
  le 500 sont maintenant couverts par tests/test_integration.py.


## 2. Défauts trouvés

| Symptôme | Test qui l'a révélé | Correction |
| --- | --- | --- |
| `{"text": "   "}` reçoit bien 422, mais `detail` est une chaîne (`'texte vide'`) au lieu de la liste standard de FastAPI : le schéma laisse passer les espaces, puis `predict()` lève `ValueError`, que `main.py` convertit en 422. Deux formes pour un même refus. | `test_frontieres_du_contrat[texte-espaces]` et `test_propriete_texte_blanc` (contre-exemple minimal d'hypothesis : `' '`) | `field_validator` dans `api/schemas.py` : même règle que `predict()` (`str.strip()`), le refus vient désormais de Pydantic. Cas `\x85` ajouté : invisible, mais retiré par `strip()`. |
| Une panne du modèle qui lève `ValueError("bug interne")` reçoit 422, et le client voit le message interne. `main.py` convertissait toute `ValueError` en 422, alors que depuis l'étape B le schéma refuse déjà les textes vides : une `ValueError` à cet endroit est forcément une panne. | `test_modele_en_panne_500_sans_message_interne[ValueError]` (avant la correction : `assert 422 == 500`) | Dans `api/main.py`, la branche `except ValueError` est retirée : toute panne répond 500 « Erreur interne du serveur », avec `from None`. |
| mypy ne vérifiait pas les étiquettes : `predict()` renvoyait un `dict`, donc tout ce qui en sortait était `Any`. Une étiquette inattendue du modèle serait sortie de l'API sans contrôle. | `mypy api` une fois le retour typé (`.upper()` renvoie un `str`, pas un `Literal`), puis `test_etiquettes_inconnues_refuse_de_demarrer` | `TypedDict` et `Literal["POSITIVE", "NEGATIVE", "INDETERMINE"]` sur tout le chemin de l'étiquette ; `.upper()` remplacé par `CORRESPONDANCE` ; classes du modèle vérifiées au démarrage. |
| Un texte de mots inventés reçoit `NEGATIVE` à 0,5162 : sans mot connu, le vecteur TF-IDF est nul et seule l'ordonnée à l'origine décide. | Essai dans `/docs` (trois textes inventés, même score) | Abstention : sous `SEUIL_ABSTENTION` (0,60), l'étiquette devient `INDETERMINE`. |

## 3. Seuil d'abstention

- Trois points de la courbe (`python src/courbe_seuil.py`, jeu de test de 58 avis) :
  à 0,50 : répond à 58 avis, exactitude 0,879, 7 erreurs, 0 vers un humain ;
  à 0,60 : répond à 42 avis, exactitude 0,952, 2 erreurs, 16 vers un humain ;
  à 0,70 : répond à 37 avis, exactitude 1,000, 0 erreur, 21 vers un humain.
- Seuil retenu : 0,60 ; part des avis envoyés à un humain : 16 sur 58 (28 %) ; justification :
  ce seuil évite 5 des 7 erreurs pour seulement 16 avis à relire. Monter à 0,70 supprime les
  2 dernières erreurs mais envoie 5 avis de plus à un humain ; 0,60 garde l'automatisation utile
  tout en confiant à un humain les cas où le modèle hésite.

## 4. Jeu d'or

- Bilan (`python src/bilan_jeu_or.py`) : justes 4, abstentions 10, erreurs franches déclarées 6, sur 20 avis.
- Ce que ces chiffres disent du modèle : seuls 4 avis sur 20 reçoivent un verdict juste, et la moitié part vers
  un humain : nos avis, plus difficiles que le jeu de démonstration, sont loin de ce que le modèle a appris.
  Les 6 erreurs franches sont toutes des avis mitigés, des négations ou des critiques indirectes (« bien, mais… »,
  « je ne peux pas dire que je suis déçu », « si seulement… ») : le sac de mots compte les mots positifs
  sans voir ce qui retourne la phrase. L'abstention en rattrape une partie, pas toutes : 6 erreurs passent
  avec une confiance au-dessus de 0,60 (jusqu'à 0,76).
 
## 5. Outils statiques

- Remarques au départ : ruff 15, mypy 0 (aucun problème trouvé sur les 4 fichiers de api/).
  ruff : B904 ×2, I001 ×3, F401 ×2, B905 ×2, E741 ×6. Nous trouvons 15 remarques et non 11
  parce que l'interface de démonstration en ajoute quatre (I001 dans ui/app.py,
  E741 ×3 dans ui/helpers.py).
- Parmi les défauts de la partie 2, combien ruff et mypy avaient-ils signalés ?
  Qu'en concluez-vous ? Aucun. Les remarques de ruff portaient sur le style et l'ordre des imports, et mypy
  était muet parce que `predict()` renvoyait un `dict` sans type. Tous les défauts ont été trouvés par des tests
  (limites, hypothesis, intégration) ou à la main dans `/docs`. mypy n'a vu le problème des étiquettes qu'une fois
  le contrat typé avec `TypedDict` et `Literal`. Les outils statiques ne remplacent pas les tests, et mypy ne
  protège que ce qui est typé.
