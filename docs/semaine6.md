# Semaine 6 : le paquet, notes du binôme

> Trois questions, quelques phrases chacune. Répondez avec ce que vous avez observé.

## 1. Pourquoi le modèle n'est-il pas dans la roue ? Comment le paquet le trouve-t-il ?

La roue ne contient que du code : `api`, `sentiment_app` et `ui`, plus ses métadonnées. Nous l'avons
vérifié en listant son contenu : ni `tests`, ni `data`, ni `models`, ni `src`. Le modèle a son propre
cycle de vie : on le réentraîne sur de nouveaux avis sans republier le code, et on change le code sans
réentraîner. Le paquet le trouve avec `chemin_modele()` : la variable d'environnement `SENTIMENT_MODELE`
si elle est définie, sinon `models/sentiment.joblib` à côté du code. Installée hors du dépôt et sans
la variable, la roue cherche dans `...\roue-tp6\Lib\site-packages\models\sentiment.joblib`, ne le trouve
pas et le dit : « modèle introuvable », avec le chemin cherché et les deux remèdes, code de sortie 1.

## 2. Qu'est-ce qui a changé dans api/model.py quand predict() est entré dans le paquet, et pourquoi est-ce mieux ?

Avant, `api/model.py` ajoutait `src/` au chemin de Python (`sys.path.insert`) puis importait `predict`,
avec deux `# noqa: E402` pour faire taire ruff. Maintenant il écrit simplement
`from sentiment_app.predict import charger_modele` et `from sentiment_app.predict import predict`.
L'import ne dépend plus de l'endroit où se trouve le fichier ni du dossier d'où l'on lance l'API :
il marche pareil dans le dépôt, dans la roue installée et en CI. ruff et mypy ne signalent rien, et
`tests/test_packaging.py` vérifie qu'aucun `sys.path` ne revient dans `api/`. La commande `sentiment
predict` passe par le même `api/model.py` : elle applique le même seuil d'abstention que l'API
(`INDETERMINE` 0,5162 pour « xqzvb wlkptr grombu »).

## 3. La roue installée hors du dépôt : qu'a-t-il fallu lui fournir, et pourquoi scikit-learn est-il épinglé dans pyproject.toml ?

Dans un environnement neuf (`%TEMP%\roue-tp6`, Python 3.11), `pip install` de la roue a installé seul
ses dépendances, lues dans ses métadonnées : FastAPI 0.115, uvicorn 0.30, Pydantic 2, scikit-learn
1.5.2 et joblib. Il a seulement fallu lui fournir le modèle, par `SENTIMENT_MODELE` : avec la variable,
`sentiment predict` donne `POSITIVE` 0,777, comme dans le dépôt. scikit-learn est épinglé en 1.5 parce
qu'un modèle sauvegardé avec joblib ne se relit de façon sûre qu'avec la version qui l'a produit :
une autre version peut échouer au chargement (`AttributeError ... 'multi_class'`). La CI entraîne donc
avec la même version que celle que déclare le paquet. Streamlit n'est pas installé par défaut : il est
en dépendance optionnelle (`[ui]`), car le serveur seul n'en a pas besoin.

## Essais refaits sur le poste de Hiba (T38 à T40)

pip install -e . puis sentiment --version : 0.6.0. sentiment predict : POSITIVE 0,777 et INDETERMINE 0,5162.
Roue construite (api, sentiment_app, ui ; ni tests, ni data, ni models, ni src), installée dans un environnement neuf : scikit-learn 1.5.2 installé.
Sans SENTIMENT_MODELE : message « models/sentiment.joblib absent : lancez python src/train.py » (code de sortie 1).
Avec la variable : POSITIVE 0,777.
