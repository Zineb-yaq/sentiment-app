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
- Après (étape D) : … % ; lignes exclues de la mesure et pourquoi : …

## 2. Défauts trouvés

| Symptôme | Test qui l'a révélé | Correction |
| --- | --- | --- |
| `{"text": "   "}` reçoit bien 422, mais `detail` est une chaîne (`'texte vide'`) au lieu de la liste standard de FastAPI : le schéma laisse passer les espaces, puis `predict()` lève `ValueError`, que `main.py` convertit en 422. Deux formes pour un même refus. | `test_frontieres_du_contrat[texte-espaces]` et `test_propriete_texte_blanc` (contre-exemple minimal d'hypothesis : `' '`) | `field_validator` dans `api/schemas.py` : même règle que `predict()` (`str.strip()`), le refus vient désormais de Pydantic. Cas `\x85` ajouté : invisible, mais retiré par `strip()`. |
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

- Bilan (`python src/bilan_jeu_or.py`) : justes …, abstentions …, erreurs franches déclarées …
- Ce que ces chiffres disent du modèle : …

## 5. Outils statiques

- Remarques au départ : ruff 15, mypy 0 (aucun problème trouvé sur les 4 fichiers de api/).
  ruff : B904 ×2, I001 ×3, F401 ×2, B905 ×2, E741 ×6. Nous trouvons 15 remarques et non 11
  parce que l'interface de démonstration en ajoute quatre (I001 dans ui/app.py,
  E741 ×3 dans ui/helpers.py).
- Parmi les défauts de la partie 2, combien ruff et mypy avaient-ils signalés ?
  Qu'en concluez-vous ? …