# Rapport TP5 : MLflow et DVC

Hiba Rami, projet `sentiment-app`.

## Ce que j'ai adapté par rapport à l'énoncé

Le TP est fait sur mon dépôt `sentiment-app` tel qu'il était à la fin du TP6, pas sur le kit livré. Trois différences
expliquent que mes chiffres ne sont pas ceux de l'énoncé :

- mon jeu de démonstration a deux classes (`positive`, `negative`), pas de classe `neutre` ;
- `prepare.py` retire **98 doublons** sur les 290 avis générés. Il reste 192 avis : 153 en entraînement, 39 en test.
  Avant ce TP, le modèle était évalué sans dédoublonnage et obtenait F1 = 0,879. Ce score était gonflé : une même
  phrase pouvait se retrouver dans le train et dans le test. Après nettoyage, la même configuration (n = 2) ne fait plus
  que 0,7947 ;
- MLflow est en 2.17 (la version épinglée dans `requirements.txt`), pas en 3.x. Les alias du registre et
  `log_model` fonctionnent de la même façon pour ce TP.

Deux problèmes d'installation rencontrés :

- DVC 3.55 plantait au `dvc init` (`cannot import name '_DIR_MARK'` de `pathspec`). Le rétrograder cassait mypy dans
  le hook pre-commit, donc je suis passée à DVC 3.67, qui accepte la version récente de `pathspec`. MLflow 2.17
  ne supporte pas SQLAlchemy 2.1, qui est maintenant épinglé en 2.0 ;
- `dvc push` répondait « Everything is up to date » alors que le remote était vide. La cause : la règle `data/*`
  de mon `.gitignore` faisait croire à DVC que tout le dossier `data/` était ignoré, donc il ne lisait pas
  `data/demo_reviews.csv.dvc`. J'ai supprimé ces règles et je laisse DVC gérer `data/.gitignore` et `models/.gitignore`.

Le remote DVC est un dossier local : `C:/Users/HP/dvc-remote`. La base MLflow est `sqlite:///mlflow.db`.

## Les trois essais

| n-gramme | F1 macro (test) | Vocabulaire | Run MLflow |
| --- | --- | --- | --- |
| 1 | 0,7692 | 112 termes | `e66c7c34eca54c7985bc006ca338953d` |
| 2 | 0,7947 | 277 termes | `1bff8ab7f9734552b97fff305efd08e4` |
| 3 | **0,8718** | 472 termes | `bedffb0eae73458088f30a7a3f490ed1` |

Lancés avec `dvc repro` (n = 2) puis `dvc exp run --set-param train.ngram_max=1` et `=3`. Après les essais, j'ai gardé
n = 3 comme référence dans `params.yaml` : c'est le meilleur essai et le modèle promu.

![Comparaison des trois runs dans MLflow](docs/captures/tp5-mlflow-comparaison.png)

Autres observations :

- `min_df` de 2 à 3 : seule l'étape `train` repart, `prepare` est sautée. Avec n = 2, le F1 ne bouge pas (0,7947).
  Un second `dvc repro` ne refait rien ;
- `mlflow run . -e train -P ngram_max=3 --experiment-name sentiment-app --env-manager local` donne le même score,
  0,8718 (run `f108e83c64734ba588989b0d45608a8c`), avec un nom de run choisi par MLflow ;
- promotion : `Promu : version 1 (F1 0.8718, run bedffb0e...)`, code de retour 0. Avec `min_f1: 0.90` :
  `Refusé : F1 0.8718 < seuil 0.9`, code de retour 1. Relancer `promote.py` sur le même run crée une nouvelle version
  (la version 2) : le script ne vérifie pas que le run est déjà enregistré.

![Le registre : alias champion sur la version 2](docs/captures/tp5-mlflow-registre.png)

## Réponses aux questions

**Pourquoi un vocabulaire plus long ne gagne pas toujours ?** Chez moi, c'est n = 3 qui gagne, l'inverse du jeu de
l'énoncé. Le résultat dépend des données. Mes avis mitigés sont construits sur le modèle « X au début, mais
finalement Y » : l'étiquette suit la fin de la phrase. Les trigrammes captent des suites comme « mais finalement
excellent » ou « mais finalement je », qui indiquent dans quel sens l'avis bascule. Un unigramme ne voit que « bien » et « cassé » à la fois.
En général, ajouter des n-grammes multiplie les colonnes (112, puis 277, puis 472 termes), mais chaque n-gramme long
apparaît dans très peu d'avis. Avec 153 avis d'entraînement, beaucoup de ces colonnes ne servent qu'à apprendre par cœur
quelques phrases : le modèle surapprend et généralise moins bien. `min_df` en coupe une partie (avec `min_df=3`
et n = 3, le F1 tombe à 0,8205). Il faut aussi relativiser : le test ne compte que 39 avis, un avis bien ou mal classé
déplace le F1 d'environ 0,025. L'écart entre n = 1 et n = 2 n'est donc pas significatif.

**Limite de la prédiction.** « Le service est décevant. » est classé `positive`, avec le modèle local comme avec
`models:/sentiment@champion`. Le mot « décevant » n'est pas dans le vocabulaire : le jeu de démonstration ne le
contient jamais. Le modèle ne voit que « service », présent dans des avis des deux classes, et la décision se joue
presque au hasard. Ce n'est pas un problème de seuil, il faut des données plus variées.

**Bonus : `dvc.yaml` ou `MLproject` ?** `dvc.yaml` décrit un pipeline : plusieurs étapes, leurs dépendances
(fichiers, paramètres) et leurs sorties. DVC compare les hashs et ne relance que ce qui a changé. `dvc.lock` fige
l'état exact des données et des sorties. `MLproject` décrit seulement comment lancer **un** point d'entrée, avec ses
paramètres et son environnement (`python_env.yaml`). MLflow lance la commande à chaque fois, sans savoir si les
données ont changé. Il ne connaît pas `data/prepared/`. Mon `mlflow run` ne fonctionne d'ailleurs que si
`dvc repro` a déjà produit ce dossier. Il ne versionne pas non plus les données. `MLproject` ne peut donc pas remplacer
`dvc.yaml` pour reproduire tout le pipeline. Les deux outils se complètent : DVC pour les données et l'enchaînement,
MLflow pour suivre et comparer les runs et gérer le registre.

**Exercice `ngram_max < 1`.** `construire_pipeline(0, 2, 42)` ne lève rien : scikit-learn ne vérifie `ngram_range=(1, 0)`
qu'au moment du `fit`. Le pipeline était donc créé, et l'erreur arrivait plus tard, avec un message moins clair.
J'ai ajouté une vérification au début de `construire_pipeline` (`ValueError` si `ngram_max < 1`), testée par
`test_ngram_max_inferieur_a_1_refuse`.

## Justification du seuil `min_f1 = 0.85`

J'ai repris le seuil utilisé depuis la semaine 2 (`SEUIL_F1 = 0.85` dans `tests/test_model.py`). Ainsi, un modèle
promu est aussi un modèle qui passe les tests du dépôt. Sur ce jeu, n = 1 et n = 2 sont refusés et seul n = 3
passe. Le seuil filtre donc vraiment. Je ne l'ai pas monté à 0,90 : avec 39 avis de test, un seul avis de plus ou de
moins fait varier le F1 d'environ 0,025, et le refus dépendrait du hasard du découpage. Avec un vrai jeu (Allociné), je
le remonterais, puisque le modèle y atteignait 0,92.

## Tests

Nouveaux fichiers : `test_prepare.py` (3 tests), `test_mlflow_tracking.py` (5), `test_promote.py` (2),
`test_pipeline_files.py` (4). Les tests MLflow écrivent dans une base SQLite temporaire, jamais dans `mlflow.db`.

```
$ pytest -q
122 passed, 3 xfailed in 106.41s (0:01:46)
```

Le nouveau modèle a changé le comportement du jeu d'or : trois avis déclarés comme erreurs franches
(lignes 2, 3 et 8) sont maintenant des abstentions (`INDETERMINE`). Les tests `xfail(strict=True)` l'ont signalé, et j'ai
retiré ces trois déclarations. Le bilan (`src/bilan_jeu_or.py`) donne maintenant 4 justes, 13 abstentions et 3 erreurs franches déclarées,
contre 4, 10 et 6 à la semaine 4 : moins d'erreurs franches, mais un modèle plus souvent incertain, puisqu'il
apprend sur moins d'avis.
