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
| … | … | … |

## 3. Seuil d'abstention

- Deux ou trois points de la courbe (`python src/courbe_seuil.py`) : …
- Seuil retenu : … ; part des avis envoyés à un humain : … ; justification : …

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