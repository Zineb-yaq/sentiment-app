# Semaine 5 : l'interface, notes du binôme

> Trois questions, quelques phrases chacune. Répondez avec ce que vous avez observé.

## 1. Pourquoi l'interface n'importe-t-elle jamais `predict()` ni le fichier `.joblib` ?

La page est un client de l'API comme un autre : elle n'importe que `ui.client`, qui envoie `POST /predict`
à l'adresse de l'API (port 8000). C'est l'API qui charge le modèle et applique le seuil d'abstention.
Si la page chargeait le `.joblib` elle-même, il y aurait deux copies de la logique (le seuil, les étiquettes)
qui pourraient diverger, et chaque réentraînement demanderait de toucher à l'interface. Ici, un modèle
réentraîné ou une API déplacée sur un autre serveur (variable `API_URL`) ne demande aucune modification
de la page. Nous l'avons vu : la page affiche exactement ce que renvoie l'API, 78 % pour l'avis positif
(score 0,777) et 75 % pour l'avis négatif (0,7465).

## 2. Que montre l'interface quand le modèle hésite, et pourquoi est-ce mieux qu'un verdict forcé ?

Pour « xqzvb wlkptr grombu », la page affiche « Je ne sais pas : à faire vérifier par un humain », 52 %,
et un encadré : la confiance est sous le seuil d'abstention. Avant le TP4, ce même texte recevait
NEGATIVE avec la même confiance (0,5162) : un verdict au hasard, présenté comme une réponse. Sans aucun
mot connu, le modèle ne sait rien ; le dire évite qu'un agent agisse sur une fausse certitude, et
envoie le cas à un humain. Le score reste affiché : l'utilisateur voit à quel point le modèle hésite.

## 3. Que voit l'utilisateur quand l'API tombe ? Et le fichier `data/avis_exemple.csv` : combien d'avis partent vers un humain ?

API arrêtée (Ctrl+C) puis page rechargée : en haut de la page, « API injoignable : lancez d'abord
uvicorn api.main:app ». Pas de trace d'erreur Python : le client transforme l'échec de connexion en
message clair, et comme Streamlit réexécute tout le script à chaque action, l'état de l'API est revérifié
à chaque rechargement. De même, trois espaces donnent l'avertissement « Texte refusé : vide, fait d'espaces,
ou de plus de 2000 caractères. » (réponse 422 de l'API).
Le fichier d'exemple donne 3 avis positifs, 2 négatifs et 1 indéterminé
(`{'INDETERMINE': 1, 'NEGATIVE': 2, 'POSITIVE': 3}`) : 1 avis sur 6 part vers un humain,
« xqzvb wlkptr grombu ». Le tableau peut être téléchargé en `resultats.csv`.
Essais refaits sur le poste de Hiba : mêmes messages et même résumé 

