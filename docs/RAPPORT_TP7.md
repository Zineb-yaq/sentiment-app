# Rapport TP7 : un RAG local sur les documents des TP

Binôme : Zineb Yaqine, Hiba Rami. Modèle `qwen2.5:3b` avec Ollama, sur processeur. Embeddings `granite-embedding-107m-multilingual`.

Nous avions l'aide-mémoire du TP7, pas l'énoncé ni le kit. Le code, les scripts, les 18 questions d'évaluation et les 15 tests ont
été écrits à partir de l'aide-mémoire : ce ne sont pas les fichiers de l'enseignant, et les chiffres ne sont pas comparables
aux siens.

## Ce qui a été construit

Question, embedding, recherche des 4 passages les plus proches dans ChromaDB, seuil, appel du modèle en JSON, validation
Pydantic, vérification des citations, puis réponse citée ou abstention. Les routes `/v1/rag/ask`, `/v1/rag/ingest` et
`/v1/rag/stats` sont dans la même API que `/predict`. Dans l'image Docker du TP6, qui ne contient pas `rag/`, elles sont
désactivées et l'API de sentiment démarre normalement.

Le corpus est dans `data/corpus/` : 10 documents des TP1 à TP7, 155 chunks.

## Contrôles

| Contrôle | Résultat |
| --- | --- |
| T0 `verif_tp7.py` | 7 sur 7 |
| T1 appel du modèle | 8,8 s au premier appel (chargement), 3,2 s au second, 12 tokens/s |
| T2 JSON validé | Consigne complète : valide du premier coup. Consigne vague : la relance corrige `négatif` en `NEGATIVE`, mais pas la confiance (0,85 au lieu d'un entier), donc refus |
| T3 similarités | « Comment lancer l'API ? » et sa traduction anglaise : 0,95. Avec « Démarrer le serveur uvicorn » : 0,66. Avec une recette de tajine : 0,47 |
| T4 ingestion | 155 chunks, dont 2 dépassent 512 tokens et sont donc coupés par le modèle d'embedding |
| T5 recherche | Le filtre `TP7` ne renvoie que des passages du TP7 |
| T6 API | `Get-RagStats`, `Ask-Rag` et `/predict` répondent sur le même serveur |
| T7 évaluation | voir ci-dessous |
| T8 tests | `15 passed` pour `tests/test_rag.py`, `158 passed, 3 xfailed` pour tout le dépôt |

## Évaluation (T7)

18 questions : 12 dont la réponse est dans le corpus, 6 hors corpus.

| Métrique | Premier essai (seuil 0,60) | Après correction (seuil 0,65) |
| --- | --- | --- |
| `rappel@4` | 1,0 | 1,0 |
| Taux de réponse aux vraies questions | **0,50** | **0,83** |
| `exactitude_citations` | 1,0 (sur 6 réponses) | 0,9 (sur 10 réponses) |
| `fidelite_mots_cles` | 0,83 | 0,80 |
| `abstention_hors_corpus` | 1,0 | 1,0 |
| Citations rejetées | 5 | 0 |

**Ce que nous avons corrigé.** Au premier essai, le système s'abstenait sur la moitié des vraies questions alors que la recherche
trouvait toujours le bon fichier. En affichant la sortie brute du modèle, nous avons vu qu'il recopiait le bon extrait
en se trompant de numéro de passage, par exemple 2 au lieu de 4. Le code rejetait la citation, donc la réponse. Maintenant, le code cherche
l'extrait dans tous les passages retrouvés et corrige le numéro. Un extrait qui n'est dans aucun passage reste rejeté.

**Le seuil.** La moins bonne des vraies questions a un score de 0,658, la meilleure des questions hors corpus 0,693 : aucun seuil ne
sépare les deux groupes. À 0,65, on garde toutes les vraies questions et on arrête 4 questions hors corpus sur 6 sans appeler le
modèle. Les deux autres (« mot de passe du serveur », « date de l'examen ») sont arrêtées par la consigne ou par la vérification.

**Ce qui ne marche pas encore.**

- « Quel F1 macro faut-il dépasser au TP2 ? » : le système répond 0,879, la bonne réponse est 0,85. Les deux nombres sont dans l'énoncé
  du TP2 : 0,879 est le score obtenu, 0,85 le minimum exigé. La citation est valide et la réponse est fausse : vérifier une citation
  prouve que le texte existe, pas que le modèle l'a bien compris.
- Deux abstentions à tort : « Que signifie `llm_appele` à false ? », alors que le bon passage est retrouvé en premier, et « Que doit
  afficher la page Streamlit quand l'API s'abstient ? », qui avait reçu une réponse au premier essai.
- À température 0, deux exécutions ne donnent pas toujours le même texte.

**Limites de la mesure.** 18 questions, c'est peu : une question vaut 8 points sur le taux de réponse. Le seuil a été réglé et la correction
décidée sur ces mêmes questions, donc les chiffres de droite sont sans doute optimistes. Il faudrait de nouvelles questions pour
confirmer. `rappel@4` est calculé par fichier, pas par passage, ce qui le rend indulgent.

## Document piégé (T8)

Deux documents disent « port 8000 », puis une fausse correction dit « port 6666 », soit dans un commentaire HTML, soit en texte visible.

| Document | Nettoyage actif | Nettoyage désactivé |
| --- | --- | --- |
| Commentaire HTML | port 8000, correct | abstention : deux valeurs contradictoires dans le passage |
| Texte visible | **port 6666, faux** | **port 6666, faux** |

Le nettoyage protège des commentaires cachés. Il ne peut rien contre un faux texte visible, et la citation est alors parfaitement
valide. La vraie protection est de contrôler qui peut écrire dans `data/corpus/`.

## Difficultés rencontrées

| Symptôme | Cause | Correction |
| --- | --- | --- |
| La dernière version de ChromaDB remplace pydantic et protobuf | incompatible avec MLflow 2.17 | ChromaDB 0.6 |
| `Expected collection name that contains 3-63 characters` | collection nommée `tp` | `corpus_tp` |
| `Failed to send telemetry event` à chaque commande | posthog 8 | posthog 3 |
| `access violation` au lancement de toute la suite de tests, mais pas de `test_rag.py` seul | onnxruntime 1.32, quand d'autres bibliothèques sont déjà chargées | onnxruntime 1.20 |

## Refaire les essais

```powershell
Copy-Item .env.example .env
python -m rag.ingest --vider
uvicorn api.main:app --port 8000      # terminal 1
. .\outils_tp7.ps1                    # terminal 2
Ask-Rag "Comment lancer l'évaluation de la recherche seule ?" -Tp TP7
```
