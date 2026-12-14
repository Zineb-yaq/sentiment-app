# Rapport TP6 : l'API dans Docker, déployée avec Docker Compose

Binôme : Zineb Yaqine, Hiba Rami. Poste : Windows 11, Docker 29.1.2, Compose 2.40.3.

## Adaptations par rapport à l'énoncé

| Énoncé | Notre dépôt | Raison |
| --- | --- | --- |
| `models/model.joblib` | `models/sentiment.joblib` | nom utilisé depuis le TP2 |
| `python:3.12-slim` | `python:3.11-slim` | version qui a entraîné le modèle, et celle de la CI |
| `requirements.txt` | `requirements-api.txt` (5 paquets) | `requirements.txt` contient torch, MLflow et DVC, inutiles pour répondre à `/predict` |
| `COPY api` | `COPY sentiment_app` puis `COPY api` | depuis le TP de packaging, l'API importe `sentiment_app` |
| `MODEL_PATH` dans `api/model.py` | lu par `chemin_modele()` dans `sentiment_app/predict.py` | le chargement du modèle est là ; `SENTIMENT_MODELE` reste accepté et passe en premier |

Nous n'avions pas le kit `appliquer_tp6.py`. `scripts/smoke_test.py` (9 vérifications), `tests/test_tp6_conformite.py`
(21 tests) et `ui/Dockerfile` ont été écrits d'après l'énoncé. Ce ne sont pas les fichiers de l'enseignant, et l'étape
« 19 failed, 1 passed » du T1 n'a donc pas pu être reproduite.

## Mesures

| Mesure | v1 (naïve) | v2 (cache) | v3 (deux étapes) |
| --- | --- | --- | --- |
| Taille de l'image | 788 Mo | **612 Mo** | 649 Mo |
| Couche des dépendances | 422 Mo | 329 Mo | 358 Mo |
| Construction à froid | 107 s | 94 s | 105 s |
| Relance sans changement | 4,8 s | non mesuré | non mesuré |
| Après modification de `api/main.py` | **95 s** | **4,3 à 8,0 s** | non mesuré |
| Après modification des dépendances | non mesuré | 89 s | non mesuré |

- **Contexte** : 2,01 Go sans `.dockerignore` (envoyé en 123 s), 75 Ko avec.
- **Objectif O2 (moins de 5 s)** : atteint deux fois sur trois avec `Measure-Command` (4,8 s, 8,0 s, 4,3 s). Dans tous les cas
  l'installation des dépendances est `CACHED`. Les étapes de construction elles-mêmes prennent environ 1,5 s ; le reste est
  le temps de réponse de Docker Desktop, sur un poste dont le disque était presque plein.

La mesure du contexte a été faite avec un Dockerfile temporaire qui monte le contexte (`RUN --mount=type=bind`) au lieu de
le copier : `COPY . .` aurait dupliqué 2 Go dans l'image. Pour constater la présence de `.env` dans l'image v1, nous avons
construit la v1 en n'excluant que `.venv` et `.git` : `ls -a /app` montre bien `.env`, `mlflow.db`, `data` et `models`.

## Conteneur lancé à la main (T6)

`/health` répond 200, `/predict` renvoie `POSITIVE` (0,6956), l'état est `healthy` et `id` donne `uid=10001(appuser)`.

| Panne provoquée | Constat |
| --- | --- |
| Sans volume | `FileNotFoundError: modèle introuvable : /models/sentiment.joblib`, puis `Application startup failed. Exiting.` |
| `--host 127.0.0.1` | `curl: (52) Empty reply from server` depuis le poste, alors que la même requête faite dans le conteneur répond 200 |

## Compose (T8 à T11)

- **Expérience T9** (`MODEL_PATH` vers un fichier absent) : l'API redémarre en boucle, Compose affiche
  `dependency failed to start: container sentiment-app-api-1 is unhealthy`, et `ui` reste à l'état `Created`.
- **T10** : avec `UVICORN_LOG_LEVEL=warning` dans `.env`, `up` recrée le conteneur `api` et les lignes `GET /health` disparaissent
  des journaux, sans reconstruire l'image. Il reste deux lignes `INFO` : elles viennent du journal propre à l'API
  (`logging.basicConfig` dans `api/main.py`), que cette variable ne règle pas.
- **T11** : sans `--profile tracking`, `mlflow` n'apparaît pas. Avec, il répond 200 après 8 s. Après `down`, le volume
  `sentiment-app_mlflow-data` existe toujours.

## Test de réception (T12)

```text
[OK] docker compose up --wait
[OK] GET /health répond 200 : {"status":"OK","model":"tfidf-logreg (TP2, models/sentiment.joblib)"}
[OK] modèle chargé depuis le volume
[OK] POST /predict rend POSITIVE : {"label":"POSITIVE","score":0.6676,...}
[OK] POST /predict rend NEGATIVE : {"label":"NEGATIVE","score":0.806,...}
[OK] texte vide refusé : code 422
[OK] interface Streamlit : ok
[OK] utilisateur non root : uid 10001
[OK] aucun .env ni .venv dans l'image : . .. api sentiment_app
Résultat : 9/9 vérifications réussies
```

`pytest -q` sur tout le dépôt : `143 passed, 3 xfailed`.

## Questions

**Q1. Cache.** Docker réutilise une couche si l'instruction et les fichiers qu'elle copie n'ont pas changé. Dès qu'une couche
change, toutes les suivantes sont refaites. En v1, `COPY . .` vient avant `pip install` : un commentaire dans `api/main.py`
change l'empreinte de cette copie, donc les dépendances sont réinstallées (95 s). En v2, seul `requirements-api.txt` est copié
avant `pip install`, et le code vient après : la couche de 329 Mo reste en cache (environ 5 s). Si on modifie
`requirements-api.txt` en v2, tout ce qui suit est refait, installation comprise : 89 s.

**Q2. Réseau.** (a) Un conteneur a sa propre interface `127.0.0.1`. Un serveur lié à cette adresse n'accepte que les requêtes
venues du conteneur, et le port publié par `-p` arrive par une autre interface. C'est notre panne 2 : 200 dans le conteneur,
réponse vide depuis le poste. `0.0.0.0` écoute sur toutes les interfaces. (b) Pour la même raison, `localhost` dans `ui`
désigne le conteneur `ui`. Testé depuis `ui` : `http://api:8000/health` répond 200, `http://localhost:8000` donne
`Connection refused`. Compose fournit un DNS où chaque service porte son nom.

**Q3. Multi-étapes.** Non : la v3 fait 649 Mo, la v2 612 Mo. L'essentiel est dans les dépendances (358 Mo sur 649, surtout
scikit-learn, scipy et numpy) et l'image de base (environ 140 Mo). Il faut les deux à l'exécution, donc la seconde étape recopie
tout, plus le `pip` du nouvel environnement virtuel. Le gain est fort quand la construction a besoin d'outils inutiles ensuite :
un compilateur (`gcc`) pour des paquets sans roue précompilée, ou un langage compilé dont on ne garde que le binaire.

**Q4. Modèle en volume.** Avantages : on change de modèle sans reconstruire l'image, et l'image reste générale et sans donnée.
Inconvénients : l'image seule ne démarre pas (panne 1), et rien ne garantit que le modèle monté va avec le code, par exemple pour
la version de scikit-learn. Nous l'embarquerions pour un déploiement sur plusieurs machines ou sur Kubernetes : une étiquette
d'image désigne alors exactement un code et un modèle, et un retour arrière rétablit les deux.

**Q5. Hygiène et secrets.** Premier risque : `.env` était dans l'image v1, donc toute personne qui télécharge l'image lit nos
clés. Le supprimer dans une couche suivante ne suffit pas, il reste dans la précédente. Second risque : 2 Go envoyés à chaque
construction, avec un `.venv` Windows inutilisable sous Linux, l'historique Git et les données. Pour une clé d'API, nous la
donnerions à l'exécution : `env_file` avec un `.env` ignoré par Git en développement, les secrets de Compose ou un coffre en
production. Jamais `ENV` ni `ARG`, qui restent visibles avec `docker history`.

## Bonus : image autonome

`Dockerfile.autonome` part de `sentiment-api:tp6` et copie le modèle avec `--chown=appuser:appuser`. La première tentative échoue :
`"/models/sentiment.joblib": not found`, car `.dockerignore` exclut `models/` et le fichier n'arrive jamais dans le contexte.
Nous n'avons pas touché à `.dockerignore` : Docker utilise `Dockerfile.autonome.dockerignore` à sa place quand il existe. Il
exclut tout sauf le modèle. Résultat : `docker run -p 8002:8000 sentiment-api:autonome` répond sur `/health` sans aucun
montage (`Mounts: []`), et le fichier appartient à `appuser`.

## Difficultés rencontrées

| Symptôme | Cause | Correction |
| --- | --- | --- |
| Une construction v1 échoue dans `pip install`, empreinte SHA-256 différente de celle attendue | paquet mal téléchargé, `pip` l'a refusé | relance, réussie |
| Disque C: descendu sous 1 Go | caches de nos constructions à répétition et fichiers d'échange | suppression de nos seuls caches avec `docker buildx prune --filter id=...` |

## Répartition du travail

À compléter par le binôme.
