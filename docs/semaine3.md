# Semaine 3 : le seuil d'incertitude
Nous retenons le seuil par défaut de 0,60 : en dessous de 60 % de confiance, l'interface affiche « à vérifier » au lieu d'un verdict tranché. Sur le jeu de démonstration (290 avis), avec le modèle entraîné sur Allociné, ce seuil envoie 117 avis à un agent, contre 0 à 0,50 et 234 à 0,75, et l'interface annonce 210 négatifs (72,4 %) alors que le fichier n'en contient que 145, ce qui montre que le modèle se trompe surtout sur les avis mitigés et sur un vocabulaire (livraison, produit) différent de celui des critiques de films. Ce compromis nous paraît juste parce qu'un avis mal classé se requalifie d'un clic (fiche du cas 3) : 0,60 laisse le modèle trancher les cas nets tout en confiant à un humain ceux où il hésite, alors que 0,75 remplirait la file humaine et ferait perdre l'intérêt de l'automatisation.



## Semaine 3 : l'API FastAPI

### Pourquoi l'API refuse-t-elle de démarrer sans modèle plutôt que de répondre 503 ?

(Vos phrases. Appuyez-vous sur T20 : l'échec arrive au démarrage, dans lifespan,
avec le message « FileNotFoundError: models/sentiment.joblib absent : lancez
git add docs/semaine3.md
git commit -m "Semaine 3 : reponses aux deux questions sur l'API"
git push
 » puis « Application startup failed ».)

### Un texte vide est refusé deux fois, par Pydantic puis par predict() : est-ce redondant ?

(Vos phrases. Appuyez-vous sur T18 : {"text": ""} reçoit 422 ; que se passerait-il
si une autre partie du code appelait predict() sans passer par l'API ?)
